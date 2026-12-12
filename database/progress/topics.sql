-- Current eligible catalogue, latest actual response per question (omissions do not erase learning).
WITH eligible AS (
 SELECT q.id,t.id AS topic_id FROM question q JOIN topic t ON t.id=q.topic_id
 JOIN macro_area a ON a.id=t.macro_area_id JOIN book b ON b.id=a.book_id
 JOIN question_revision r ON r.question_id=q.id AND r.status='published'
 AND r.revision=(SELECT MAX(rr.revision) FROM question_revision rr WHERE rr.question_id=q.id AND rr.status='published')
 WHERE b.id=:book AND b.status='published'
 AND (SELECT COUNT(*) FROM answer_option o WHERE o.revision_id=r.id)>=2
 AND (SELECT COUNT(*) FROM answer_option o WHERE o.revision_id=r.id AND o.is_correct=1)=1
), attempts AS (
 SELECT sq.question_id,z.outcome,z.id,ROW_NUMBER() OVER(PARTITION BY sq.question_id ORDER BY z.id DESC) AS rn,
 MAX(CASE WHEN z.outcome='incorrect' THEN 1 ELSE 0 END) OVER(PARTITION BY sq.question_id ORDER BY z.id ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS prior_error
 FROM quiz_response z JOIN session_question sq ON sq.id=z.session_question_id
 JOIN quiz_session s ON s.id=sq.session_id JOIN eligible e ON e.id=sq.question_id
 JOIN question_revision r ON r.id=sq.revision_id AND r.status='published'
 WHERE s.user_id=:user AND z.outcome IN ('correct','incorrect') AND sq.exposed_at IS NOT NULL
)
SELECT a.id AS area_id,a.title AS area_title,t.id AS topic_id,t.title AS topic_title,
 COUNT(e.id) AS available,COUNT(l.id) AS answered,
 SUM(CASE WHEN l.outcome='correct' THEN 1 ELSE 0 END) AS correct,
 SUM(CASE WHEN l.outcome='incorrect' THEN 1 ELSE 0 END) AS errors,
 SUM(CASE WHEN l.outcome='correct' AND l.prior_error=1 THEN 1 ELSE 0 END) AS recovered,
 SUM(CASE WHEN f.id IS NOT NULL THEN 1 ELSE 0 END) AS exposed
FROM topic t JOIN macro_area a ON a.id=t.macro_area_id JOIN book b ON b.id=a.book_id AND b.status='published'
JOIN eligible e ON e.topic_id=t.id LEFT JOIN attempts l ON l.question_id=e.id AND l.rn=1
LEFT JOIN first_exposure f ON f.question_id=e.id AND f.user_id=:user
WHERE b.id=:book GROUP BY a.id,a.title,t.id,t.title,a.position,t.position ORDER BY a.position,t.position,t.id
