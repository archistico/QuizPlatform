CREATE TABLE revision_media (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 revision_id INTEGER NOT NULL REFERENCES question_revision(id),
 option_id INTEGER,
 slot TEXT NOT NULL CHECK(slot IN ('prompt','option','explanation')),
 position INTEGER NOT NULL CHECK(position BETWEEN 1 AND 20),
 mime TEXT NOT NULL CHECK(mime IN ('image/png','image/jpeg')),
 width INTEGER NOT NULL CHECK(width BETWEEN 1 AND 4096),
 height INTEGER NOT NULL CHECK(height BETWEEN 1 AND 4096 AND width*height<=12000000),
 alt TEXT NOT NULL CHECK(length(trim(alt)) BETWEEN 1 AND 500),
 sha256 TEXT NOT NULL CHECK(length(sha256)=64 AND sha256 NOT GLOB '*[^0-9a-f]*'),
 content BLOB NOT NULL CHECK(typeof(content)='blob' AND length(content) BETWEEN 1 AND 5242880),
 CHECK((slot='option' AND option_id IS NOT NULL) OR (slot<>'option' AND option_id IS NULL)),
 FOREIGN KEY(option_id,revision_id) REFERENCES answer_option(id,revision_id)
);
-- statement
CREATE UNIQUE INDEX revision_media_slot ON revision_media(revision_id,slot,position) WHERE option_id IS NULL;
-- statement
CREATE UNIQUE INDEX revision_media_option ON revision_media(option_id,position) WHERE option_id IS NOT NULL;
-- statement
CREATE INDEX revision_media_revision ON revision_media(revision_id);
-- statement
CREATE TRIGGER revision_media_draft_only BEFORE INSERT ON revision_media
WHEN NOT EXISTS (SELECT 1 FROM question_revision r WHERE r.id=NEW.revision_id AND r.status='draft' AND r.revision=(SELECT MAX(x.revision) FROM question_revision x WHERE x.question_id=r.question_id))
BEGIN SELECT RAISE(ABORT,'Media requires latest draft'); END;
-- statement
CREATE TRIGGER revision_media_immutable BEFORE UPDATE ON revision_media
BEGIN SELECT RAISE(ABORT,'Media is immutable'); END;
-- statement
CREATE TRIGGER revision_media_no_delete BEFORE DELETE ON revision_media
WHEN (SELECT status FROM question_revision WHERE id=OLD.revision_id)<>'draft'
BEGIN SELECT RAISE(ABORT,'Published or retired media is immutable'); END;
-- statement
CREATE TRIGGER revision_media_guard_successor BEFORE INSERT ON question_revision
WHEN EXISTS (SELECT 1 FROM revision_media m JOIN question_revision r ON r.id=m.revision_id WHERE r.question_id=NEW.question_id AND r.revision=(SELECT MAX(x.revision) FROM question_revision x WHERE x.question_id=NEW.question_id))
BEGIN SELECT RAISE(ABORT,'Media-aware revision editor required'); END;
