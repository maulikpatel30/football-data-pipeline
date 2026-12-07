-- How each league behaves over time: goals per game and home advantage.
CREATE OR REPLACE VIEW league_season_summary AS
SELECT league, season,
       COUNT(*)                                                         AS matches_played,
       ROUND(AVG(home_goals + away_goals), 2)                           AS goals_per_game,
       ROUND(100.0 * AVG(CASE WHEN result = 'H' THEN 1 ELSE 0 END), 1)  AS home_win_pct,
       ROUND(100.0 * AVG(CASE WHEN result = 'D' THEN 1 ELSE 0 END), 1)  AS draw_pct,
       ROUND(100.0 * AVG(CASE WHEN result = 'A' THEN 1 ELSE 0 END), 1)  AS away_win_pct
FROM matches
WHERE status = 'played'
GROUP BY league, season;
