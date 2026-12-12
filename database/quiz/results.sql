-- Preserve physical responses; expose retired assignments as a separate neutral outcome.
SELECT sq.id,sq.position,sq.question_id,
 CASE WHEN r.status='retired' THEN 'invalidated' ELSE z.outcome END AS outcome,
 CASE WHEN r.status='retired' THEN NULL ELSE z.option_id END AS option_id,
 CASE WHEN qs.mode='competitive' AND f.session_question_id=sq.id AND z.id IS NOT NULL
 AND sq.exposed_at IS NOT NULL AND r.status='published' AND b.status='published'
 AND (SELECT COUNT(*) FROM answer_option o WHERE o.revision_id=r.id)>=2
 AND (SELECT COUNT(*) FROM answer_option o WHERE o.revision_id=r.id AND o.is_correct=1)=1
 AND EXISTS (SELECT 1 FROM question_revision latest WHERE latest.question_id=sq.question_id AND latest.status='published'
 AND latest.revision=(SELECT MAX(rr.revision) FROM question_revision rr WHERE rr.question_id=sq.question_id AND rr.status='published')
 AND (SELECT COUNT(*) FROM answer_option o WHERE o.revision_id=latest.id)>=2
 AND (SELECT COUNT(*) FROM answer_option o WHERE o.revision_id=latest.id AND o.is_correct=1)=1)
 THEN 1 ELSE 0 END AS competitive
FROM session_question sq JOIN quiz_session qs ON qs.id=sq.session_id
JOIN question_revision r ON r.id=sq.revision_id
JOIN topic t ON t.id=qs.topic_id JOIN macro_area a ON a.id=t.macro_area_id JOIN book b ON b.id=a.book_id
LEFT JOIN quiz_response z ON z.session_question_id=sq.id
LEFT JOIN first_exposure f ON f.user_id=qs.user_id AND f.question_id=sq.question_id
WHERE sq.session_id=? ORDER BY sq.position
