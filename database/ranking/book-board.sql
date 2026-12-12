WITH ranked AS (
 SELECT RANK() OVER (ORDER BY s.score DESC) AS position,u.id AS user_id,u.nickname,u.nickname_key,NULL AS attempted,s.score,s.calculated_at
 FROM ranking_snapshot s JOIN app_user u ON u.id=s.user_id JOIN ranking_version v ON v.id=s.ranking_version_id
 JOIN book b ON b.id=s.book_id AND b.status='published'
 WHERE s.book_id=:book AND v.code=:version AND v.parameters=:parameters AND s.qualified=1
)
-- public preview
SELECT position,nickname,score,calculated_at FROM ranked ORDER BY position,nickname_key LIMIT 100
