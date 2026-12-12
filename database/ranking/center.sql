-- One row per public board. Positions computed BEFORE filtering to the viewer.
WITH RECURSIVE eligible AS (
 SELECT q.id,t.id AS topic_id,a.id AS area_id,b.id AS book_id
 FROM question q JOIN topic t ON t.id=q.topic_id
 JOIN macro_area a ON a.id=t.macro_area_id JOIN book b ON b.id=a.book_id AND b.status='published'
 JOIN question_revision r ON r.question_id=q.id AND r.status='published'
 AND r.revision=(SELECT MAX(rr.revision) FROM question_revision rr WHERE rr.question_id=q.id AND rr.status='published')
 WHERE (SELECT COUNT(*) FROM answer_option o WHERE o.revision_id=r.id)>=2
 AND (SELECT COUNT(*) FROM answer_option o WHERE o.revision_id=r.id AND o.is_correct=1)=1
), evidence AS (
 SELECT e.book_id,e.area_id,e.topic_id,f.user_id,z.outcome,z.recorded_at
 FROM eligible e JOIN first_exposure f ON f.question_id=e.id
 JOIN session_question sq ON sq.id=f.session_question_id AND sq.question_id=f.question_id
 JOIN quiz_session s ON s.id=sq.session_id AND s.user_id=f.user_id AND s.mode='competitive'
 JOIN quiz_response z ON z.session_question_id=sq.id AND z.revision_id=sq.revision_id
 JOIN question_revision r ON r.id=sq.revision_id AND r.status='published'
 WHERE sq.exposed_at IS NOT NULL
 AND (SELECT COUNT(*) FROM answer_option o WHERE o.revision_id=r.id)>=2
 AND (SELECT COUNT(*) FROM answer_option o WHERE o.revision_id=r.id AND o.is_correct=1)=1
), topic_totals AS (
 SELECT book_id,area_id,topic_id,COUNT(*) AS available FROM eligible GROUP BY book_id,area_id,topic_id
), threshold_steps AS (
 SELECT topic_id,available,MIN(10,available) AS required FROM topic_totals
 UNION ALL
 SELECT topic_id,available,required+1 FROM threshold_steps
 WHERE :version='local-cold-v2' AND required*required<available
), topic_thresholds AS (
 SELECT topic_id,MAX(required) AS required FROM threshold_steps GROUP BY topic_id
), boards AS (
 SELECT 'book' AS kind,b.id AS book_id,0 AS topic_id,b.slug,b.title AS book_title,b.author,b.title AS title,'' AS area_title,
 COALESCE(SUM(t.available),0) AS available
 FROM book b LEFT JOIN topic_totals t ON t.book_id=b.id WHERE b.status='published' GROUP BY b.id
 UNION ALL
 SELECT 'topic',b.id,t.id,b.slug,b.title,b.author,t.title,a.title,tt.available
 FROM topic_totals tt JOIN topic t ON t.id=tt.topic_id JOIN macro_area a ON a.id=tt.area_id JOIN book b ON b.id=tt.book_id
), topic_scores AS (
 SELECT e.book_id,e.topic_id,e.user_id,COUNT(*) AS attempted,
 ROUND(100.0*SUM(CASE WHEN e.outcome='correct' THEN 1 ELSE 0 END)/COUNT(*)*(0.8+0.2*COUNT(*)/(COUNT(*)+10.0)),6) AS score
 FROM evidence e JOIN topic_thresholds t ON t.topic_id=e.topic_id JOIN app_user u ON u.id=e.user_id
 GROUP BY e.book_id,e.topic_id,e.user_id HAVING COUNT(*)>=MAX(t.required)
), scores AS (
 SELECT 'book' AS kind,s.book_id,0 AS topic_id,s.user_id,s.score
 FROM ranking_snapshot s JOIN app_user u ON u.id=s.user_id JOIN ranking_version v ON v.id=s.ranking_version_id
 JOIN book b ON b.id=s.book_id AND b.status='published'
 WHERE v.code=:version AND v.parameters=:parameters AND s.qualified=1
 UNION ALL
 SELECT 'topic',book_id,topic_id,user_id,score FROM topic_scores
), ranked AS (
 SELECT *,RANK() OVER(PARTITION BY kind,book_id,topic_id ORDER BY score DESC) AS position,
 CASE WHEN MIN(score) OVER(PARTITION BY kind,book_id,topic_id,ROUND(score,2)) <> MAX(score) OVER(PARTITION BY kind,book_id,topic_id,ROUND(score,2)) THEN 6 ELSE 2 END AS precision FROM scores
), standings AS (
 SELECT kind,book_id,topic_id,COUNT(*) AS participants,
 MAX(CASE WHEN user_id=:viewer THEN position END) AS my_position,
 MAX(CASE WHEN user_id=:viewer THEN score END) AS my_score,
 MAX(CASE WHEN user_id=:viewer THEN precision END) AS my_precision
 FROM ranked GROUP BY kind,book_id,topic_id
), activity AS (
 SELECT 'book' AS kind,book_id,0 AS topic_id,
 COUNT(DISTINCT CASE WHEN julianday(recorded_at)>=julianday(:day) THEN user_id END) AS active24,
 COUNT(DISTINCT user_id) AS active7 FROM evidence
 WHERE julianday(recorded_at) BETWEEN julianday(:week) AND julianday(:now) GROUP BY book_id
 UNION ALL
 SELECT 'topic',book_id,topic_id,
 COUNT(DISTINCT CASE WHEN julianday(recorded_at)>=julianday(:day) THEN user_id END),COUNT(DISTINCT user_id) FROM evidence
 WHERE julianday(recorded_at) BETWEEN julianday(:week) AND julianday(:now) GROUP BY book_id,topic_id
), my_topics AS (
 SELECT book_id,area_id,topic_id,COUNT(*) AS attempted FROM evidence WHERE user_id=:viewer GROUP BY book_id,area_id,topic_id
), my_areas AS (
 SELECT a.book_id,a.id AS area_id,COALESCE(SUM(t.available),0) AS available,COUNT(t.topic_id) AS available_topics,
 COALESCE(SUM(m.attempted),0) AS attempted,COUNT(m.topic_id) AS attempted_topics
 FROM macro_area a JOIN book b ON b.id=a.book_id AND b.status='published'
 LEFT JOIN topic_totals t ON t.area_id=a.id LEFT JOIN my_topics m ON m.topic_id=t.topic_id
 GROUP BY a.book_id,a.id
), area_rules AS (
 SELECT *,CASE WHEN :version='local-cold-v2' THEN MIN(20,available) ELSE 20 END AS required_questions,
 CASE WHEN :version='local-cold-v2' THEN MIN(2,available_topics) ELSE 2 END AS required_topics FROM my_areas
), my_books AS (
 SELECT book_id,SUM(attempted) AS attempted,COUNT(*) AS areas,
 SUM(required_questions) AS required_questions,
 SUM(CASE WHEN available>0 AND available_topics>0 AND attempted>=required_questions AND attempted_topics>=required_topics THEN 1 ELSE 0 END) AS ready_areas,
 MIN(CASE WHEN available>0 AND available_topics>0 AND available>=required_questions AND available_topics>=required_topics THEN 1 ELSE 0 END) AS qualifiable
 FROM area_rules GROUP BY book_id
)
SELECT b.*,:version AS policy_version,COALESCE(s.participants,0) AS participants,s.my_position,s.my_score,s.my_precision,
 COALESCE(a.active24,0) AS active24,COALESCE(a.active7,0) AS active7,
 CASE WHEN b.kind='book' THEN COALESCE(mb.attempted,0) ELSE COALESCE(mt.attempted,0) END AS my_attempted,
 CASE WHEN b.kind='book' THEN COALESCE(mb.required_questions,0) ELSE th.required END AS required,
 COALESCE(mb.areas,0) AS areas,COALESCE(mb.ready_areas,0) AS ready_areas,
 CASE WHEN b.kind='book' THEN COALESCE(mb.qualifiable,0) ELSE 1 END AS qualifiable
FROM boards b LEFT JOIN topic_thresholds th ON th.topic_id=b.topic_id AND b.kind='topic' LEFT JOIN standings s ON s.kind=b.kind AND s.book_id=b.book_id AND s.topic_id=b.topic_id
 LEFT JOIN activity a ON a.kind=b.kind AND a.book_id=b.book_id AND a.topic_id=b.topic_id
 LEFT JOIN my_books mb ON mb.book_id=b.book_id AND b.kind='book'
 LEFT JOIN my_topics mt ON mt.topic_id=b.topic_id AND b.kind='topic'
