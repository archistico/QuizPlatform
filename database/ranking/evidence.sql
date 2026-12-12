-- One row per eligible current question; only a matching first competitive exposure counts.
WITH eligible AS (
 SELECT q.id, t.id AS topic_id, a.id AS area_id
 FROM question q JOIN topic t ON t.id=q.topic_id
 JOIN macro_area a ON a.id=t.macro_area_id JOIN book b ON b.id=a.book_id
 JOIN question_revision r ON r.question_id=q.id AND r.status='published'
 AND r.revision=(SELECT MAX(rr.revision) FROM question_revision rr WHERE rr.question_id=q.id AND rr.status='published')
 WHERE b.id=:book AND b.status='published'
 AND (SELECT COUNT(*) FROM answer_option o WHERE o.revision_id=r.id)>=2
 AND (SELECT COUNT(*) FROM answer_option o WHERE o.revision_id=r.id AND o.is_correct=1)=1
), evidence AS (
 SELECT f.question_id, z.outcome
 FROM first_exposure f JOIN session_question sq ON sq.id=f.session_question_id AND sq.question_id=f.question_id
 JOIN quiz_session s ON s.id=sq.session_id AND s.user_id=f.user_id AND s.mode='competitive'
 JOIN quiz_response z ON z.session_question_id=sq.id AND z.revision_id=sq.revision_id
 JOIN question_revision r ON r.id=sq.revision_id AND r.status='published'
 WHERE f.user_id=:user AND sq.exposed_at IS NOT NULL
 AND (SELECT COUNT(*) FROM answer_option o WHERE o.revision_id=r.id)>=2
 AND (SELECT COUNT(*) FROM answer_option o WHERE o.revision_id=r.id AND o.is_correct=1)=1
)
SELECT a.id AS area_id, e.topic_id, COUNT(e.id) AS available,
 COUNT(v.outcome) AS attempted, SUM(CASE WHEN v.outcome='correct' THEN 1 ELSE 0 END) AS correct
FROM macro_area a JOIN book b ON b.id=a.book_id AND b.status='published'
LEFT JOIN eligible e ON e.area_id=a.id LEFT JOIN evidence v ON v.question_id=e.id
WHERE a.book_id=:book
GROUP BY a.id,e.topic_id ORDER BY a.position,e.topic_id
