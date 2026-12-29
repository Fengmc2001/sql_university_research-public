-- Two required subjects per session. COUNT(score) includes zero but skips NULL.
WITH totals AS (
    SELECT s.id, s.school, s.program, m.session,
           MAX(CASE WHEN m.subject = 'reading' THEN m.score END) AS reading,
           MAX(CASE WHEN m.subject = 'math' THEN m.score END) AS math,
           COUNT(m.score) AS observed,
           CASE WHEN COUNT(m.score) = 2 THEN SUM(m.score) END AS total,
           SUM(COALESCE(m.score, 0)) AS zero_filled
    FROM sample AS s JOIN mark AS m ON s.id = m.sample_id
    WHERE m.session = :session
      AND (:school = '' OR s.school = :school)
      AND (:program = '' OR s.program = :program)
    GROUP BY s.id, s.school, s.program, m.session
)
SELECT *
FROM totals
WHERE :gaps = 0 OR total IS NULL
ORDER BY school, id;
