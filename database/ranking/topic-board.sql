WITH RECURSIVE eligible AS (
 SELECT q.id, t.id AS topic_id, a.id AS area_id
 FROM question q JOIN topic t ON t.id=q.topic_id
 JOIN macro_area a ON a.id=t.macro_area_id JOIN book b ON b.id=a.book_id
 JOIN question_revision r ON r.question_id=q.id AND r.status='published'
 AND r.revision=(SELECT MAX(rr.revision) FROM question_revision rr WHERE rr.question_id=q.id AND rr.status='published')
 WHERE b.id=:book AND b.status='published'
 AND (SELECT COUNT(*) FROM answer_option o WHERE o.revision_id=r.id)>=2
 AND (SELECT COUNT(*) FROM answer_option o WHERE o.revision_id=r.id AND o.is_correct=1)=1
), evidence AS (
 SELECT f.user_id, f.question_id, z.outcome
 FROM first_exposure f JOIN session_question sq ON sq.id=f.session_question_id AND sq.question_id=f.question_id
 JOIN quiz_session s ON s.id=sq.session_id AND s.user_id=f.user_id AND s.mode='competitive'
 JOIN quiz_response z ON z.session_question_id=sq.id AND z.revision_id=sq.revision_id
 JOIN question_revision r ON r.id=sq.revision_id AND r.status='published'
 WHERE sq.exposed_at IS NOT NULL
 AND (SELECT COUNT(*) FROM answer_option o WHERE o.revision_id=r.id)>=2
 AND (SELECT COUNT(*) FROM answer_option o WHERE o.revision_id=r.id AND o.is_correct=1)=1
), totals AS (
 SELECT COUNT(*) AS available FROM eligible WHERE topic_id=:topic
), threshold_steps AS (
 SELECT available,MIN(10,available) AS required FROM totals
 UNION ALL SELECT available,required+1 FROM threshold_steps
 WHERE :version='local-cold-v2' AND required*required<available
), scores AS (
 SELECT u.id AS user_id,u.nickname, u.nickname_key, COUNT(*) AS attempted,
 ROUND(100.0*SUM(CASE WHEN v.outcome='correct' THEN 1 ELSE 0 END)/COUNT(*)*(0.8+0.2*COUNT(*)/(COUNT(*)+10.0)),6) AS score
 FROM eligible e JOIN evidence v ON v.question_id=e.id JOIN app_user u ON u.id=v.user_id
 WHERE e.topic_id=:topic GROUP BY u.id
 HAVING COUNT(*) >= (SELECT MAX(required) FROM threshold_steps)
), ranked AS (
 SELECT RANK() OVER (ORDER BY score DESC) AS position,user_id,nickname,nickname_key,attempted,score FROM scores
)
-- public preview
SELECT position,nickname,attempted,score FROM ranked ORDER BY position,nickname_key LIMIT 100
