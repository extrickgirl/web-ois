-- 1. Все клубы и число опубликованных мероприятий (включая клубы с нулём).
SELECT c.name, COUNT(e.id) AS published
FROM clubs AS c
LEFT JOIN events AS e
    ON e.club_id = c.id AND e.status = 'published'
GROUP BY c.id, c.name
ORDER BY published DESC, c.name;

-- 2. Организаторы и закреплённые за ними клубы в алфавитном порядке.
SELECT u.full_name, STRING_AGG(c.name, ', ' ORDER BY c.name) AS clubs
FROM users AS u
JOIN club_organizers AS co ON co.user_id = u.id
JOIN clubs AS c ON c.id = co.club_id
GROUP BY u.id, u.full_name
ORDER BY u.full_name;

-- 3. Студенты с двумя и более активными записями на мероприятия.
SELECT u.full_name, COUNT(r.id) AS count
FROM users AS u
JOIN registrations AS r ON r.user_id = u.id AND r.status = 'active'
WHERE u.role = 'student'
GROUP BY u.id, u.full_name
HAVING COUNT(r.id) >= 2
ORDER BY u.full_name;

-- 4. Число часов занятости каждой аудитории в ноябре 2026 (pending/published).
-- Интервалы обрезаются границами месяца, отменённые мероприятия не учитываются.
SELECT r.name,
       ROUND(COALESCE(SUM(
           EXTRACT(EPOCH FROM (
               LEAST(e.ends_at, TIMESTAMPTZ '2026-12-01 00:00+07')
               - GREATEST(e.starts_at, TIMESTAMPTZ '2026-11-01 00:00+07')
           )) / 3600
       ), 0)::numeric, 2) AS hours
FROM rooms AS r
LEFT JOIN events AS e ON e.room_id = r.id
    AND e.status IN ('pending', 'published')
    AND e.starts_at < TIMESTAMPTZ '2026-12-01 00:00+07'
    AND e.ends_at > TIMESTAMPTZ '2026-11-01 00:00+07'
GROUP BY r.id, r.name
ORDER BY hours DESC, r.name;

-- 5. Все мероприятия с тегом IT по времени начала.
SELECT e.title, e.starts_at
FROM events AS e
JOIN event_tags AS et ON et.event_id = e.id
JOIN tags AS t ON t.id = et.tag_id
WHERE t.name = 'IT'
ORDER BY e.starts_at;
