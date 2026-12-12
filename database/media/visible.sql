-- Shared authorization boundary: never return solution media for an omission/unanswered assignment.
SELECT m.id,m.option_id,m.slot,m.position,m.mime,m.width,m.height,m.alt,m.sha256
FROM revision_media m
JOIN session_question sq ON sq.revision_id=m.revision_id
JOIN quiz_session s ON s.id=sq.session_id
JOIN question_revision r ON r.id=sq.revision_id AND r.status='published'
JOIN question q ON q.id=r.question_id
JOIN topic t ON t.id=q.topic_id
JOIN macro_area a ON a.id=t.macro_area_id
JOIN book b ON b.id=a.book_id AND b.status='published'
LEFT JOIN quiz_response z ON z.session_question_id=sq.id AND z.revision_id=sq.revision_id
LEFT JOIN answer_option o ON o.id=m.option_id AND o.revision_id=m.revision_id
WHERE s.user_id=:user AND s.id=:session AND sq.id=:assignment AND sq.exposed_at IS NOT NULL
AND (m.slot IN ('prompt','option') OR (m.slot='explanation' AND z.outcome IN ('correct','incorrect')))
