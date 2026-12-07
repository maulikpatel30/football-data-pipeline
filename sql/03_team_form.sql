-- Rolling form: points and goal difference over each team's last 5 league matches.
CREATE OR REPLACE VIEW team_form AS
SELECT match_id, league, season, match_date, team, venue,
       CASE WHEN goals_for > goals_against THEN 3 WHEN goals_for = goals_against THEN 1 ELSE 0 END AS points,
       SUM(CASE WHEN goals_for > goals_against THEN 3 WHEN goals_for = goals_against THEN 1 ELSE 0 END)
           OVER w AS points_last5,
       SUM(goals_for - goals_against) OVER w AS goal_diff_last5
FROM team_matches
WINDOW w AS (PARTITION BY league, team ORDER BY match_date ROWS BETWEEN 4 PRECEDING AND CURRENT ROW);
