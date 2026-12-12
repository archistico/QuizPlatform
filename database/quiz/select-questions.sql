SELECT q.id AS question_id,r.id AS revision_id, f.id AS seen
                FROM question q JOIN topic t ON t.id=q.topic_id
                JOIN macro_area a ON a.id=t.macro_area_id JOIN book b ON b.id=a.book_id AND b.status='published'
                JOIN question_revision r ON r.question_id=q.id AND r.status='published'
                AND r.revision=(SELECT MAX(rr.revision) FROM question_revision rr WHERE rr.question_id=q.id AND rr.status='published')
                LEFT JOIN first_exposure f ON f.question_id=q.id AND f.user_id=?
                WHERE t.id=? AND (SELECT COUNT(*) FROM answer_option o WHERE o.revision_id=r.id)>=2
                AND (SELECT COUNT(*) FROM answer_option o WHERE o.revision_id=r.id AND o.is_correct=1)=1