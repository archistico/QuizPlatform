-- Close only open sessions affected by a withdrawal and without a remaining valid assignment.
UPDATE quiz_session SET status='completed'
WHERE status='open'
AND EXISTS (SELECT 1 FROM session_question sq JOIN question_revision r ON r.id=sq.revision_id
            WHERE sq.session_id=quiz_session.id AND r.status='retired')
AND NOT EXISTS (SELECT 1 FROM session_question sq JOIN question_revision r ON r.id=sq.revision_id
                LEFT JOIN quiz_response z ON z.session_question_id=sq.id
                WHERE sq.session_id=quiz_session.id AND r.status<>'retired' AND z.id IS NULL)
