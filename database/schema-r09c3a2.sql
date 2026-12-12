CREATE TABLE ranking_policy (id INTEGER PRIMARY KEY CHECK(id=1), code VARCHAR(80) NOT NULL CHECK(code IN ('local-cold-v1','local-cold-v2')));
INSERT INTO ranking_policy(id,code) VALUES(1,'local-cold-v1');
