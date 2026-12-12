SELECT t.id, t.title, t.position, a.id AS area_id, a.title AS area_title,
       COUNT(r.id) AS question_count
FROM topic t JOIN macro_area a ON a.id=t.macro_area_id
JOIN book b ON b.id=a.book_id AND b.status='published'
LEFT JOIN question q ON q.topic_id=t.id
LEFT JOIN question_revision r ON r.question_id=q.id AND r.status='published'
 AND r.revision=(SELECT MAX(rr.revision) FROM question_revision rr WHERE rr.question_id=q.id AND rr.status='published')
 AND (SELECT COUNT(*) FROM answer_option o WHERE o.revision_id=r.id)>=2
 AND (SELECT COUNT(*) FROM answer_option o WHERE o.revision_id=r.id AND o.is_correct=1)=1
WHERE b.slug=:slug
GROUP BY t.id,t.title,t.position,a.id,a.title,a.position
HAVING COUNT(r.id)>0
ORDER BY a.position,t.position,t.id
