SELECT s.id,s.mode,s.status,s.created_at,b.title AS book_title,t.title AS topic_title,
 COUNT(sq.id) AS assigned,SUM(CASE WHEN qr.status<>'retired' AND z.id IS NOT NULL THEN 1 ELSE 0 END) AS resolved,
 SUM(CASE WHEN qr.status<>'retired' AND z.outcome='correct' THEN 1 ELSE 0 END) AS correct,
 SUM(CASE WHEN qr.status<>'retired' AND z.outcome='incorrect' THEN 1 ELSE 0 END) AS errors,
 SUM(CASE WHEN qr.status<>'retired' AND z.outcome='omitted' THEN 1 ELSE 0 END) AS omitted,
 SUM(CASE WHEN qr.status<>'retired' AND sq.id IS NOT NULL AND z.id IS NULL THEN 1 ELSE 0 END) AS pending,
 SUM(CASE WHEN qr.status='retired' THEN 1 ELSE 0 END) AS invalidated
FROM quiz_session s JOIN topic t ON t.id=s.topic_id JOIN macro_area a ON a.id=t.macro_area_id JOIN book b ON b.id=a.book_id
LEFT JOIN session_question sq ON sq.session_id=s.id LEFT JOIN question_revision qr ON qr.id=sq.revision_id LEFT JOIN quiz_response z ON z.session_question_id=sq.id
WHERE s.user_id=:user AND s.id<:before
GROUP BY s.id,b.title,t.title ORDER BY s.id DESC LIMIT 21
