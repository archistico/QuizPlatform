SELECT s.id,s.topic_id,s.mode,s.created_at,b.title AS book_title,b.slug AS book_slug,t.title AS topic_title,
       COUNT(sq.id) AS total,
       SUM(CASE WHEN qr.status<>'retired' AND r.outcome IN ('correct','incorrect') THEN 1 ELSE 0 END) AS answered,
       SUM(CASE WHEN qr.status<>'retired' AND sq.exposed_at IS NOT NULL AND r.id IS NULL THEN 1 ELSE 0 END) AS pending_exposed,
       SUM(CASE WHEN qr.status='retired' THEN 1 ELSE 0 END) AS invalidated
FROM quiz_session s JOIN topic t ON t.id=s.topic_id JOIN macro_area a ON a.id=t.macro_area_id
JOIN book b ON b.id=a.book_id LEFT JOIN session_question sq ON sq.session_id=s.id
LEFT JOIN question_revision qr ON qr.id=sq.revision_id
LEFT JOIN quiz_response r ON r.session_question_id=sq.id
WHERE s.user_id=:user AND s.status='open'
GROUP BY s.id ORDER BY s.id LIMIT 1
