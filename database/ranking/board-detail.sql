-- Appended to the canonical ranked CTE of book-board/topic-board.
, ordered AS (
 SELECT ranked.*, ROW_NUMBER() OVER(ORDER BY position,nickname_key,user_id) AS row_no,
 CASE WHEN MIN(score) OVER(PARTITION BY ROUND(score,2)) <> MAX(score) OVER(PARTITION BY ROUND(score,2)) THEN 6 ELSE 2 END AS precision
 FROM ranked
), meta AS (
 SELECT COUNT(*) AS total,MAX(CASE WHEN user_id=CAST(:viewer AS INTEGER) THEN row_no END) AS my_row FROM ordered
), bounds AS (
 SELECT *,MAX(1,(total+24)/25) AS pages,
 MIN(MAX(1,(total+24)/25),CASE WHEN CAST(:mine_page AS INTEGER)=1 AND my_row IS NOT NULL THEN (my_row-1)/25+1 ELSE MAX(1,CAST(:page AS INTEGER)) END) AS page
 FROM meta
), flags AS (
 SELECT o.*,CASE WHEN row_no BETWEEN (b.page-1)*25+1 AND b.page*25 THEN 1 ELSE 0 END AS on_page,
 CASE WHEN row_no BETWEEN b.my_row-2 AND b.my_row+2 THEN 1 ELSE 0 END AS nearby
 FROM ordered o CROSS JOIN bounds b
)
SELECT b.total,b.pages,b.page,b.my_row,f.row_no,f.position,f.nickname,f.score,f.precision,f.attempted,
 CASE WHEN f.user_id=CAST(:viewer AS INTEGER) THEN 1 ELSE 0 END AS is_me,
 f.on_page,f.nearby,
 CASE WHEN f.on_page=1 AND f.row_no=(b.page-1)*25+1 AND f.position<f.row_no THEN 1 ELSE 0 END AS tie_from_previous,
 CASE WHEN f.on_page=1 AND f.row_no=b.page*25 AND EXISTS(SELECT 1 FROM ordered n WHERE n.row_no=f.row_no+1 AND n.position=f.position) THEN 1 ELSE 0 END AS tie_to_next
FROM bounds b LEFT JOIN flags f ON f.on_page=1 OR f.nearby=1
ORDER BY f.row_no
