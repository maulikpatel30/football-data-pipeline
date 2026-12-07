-- League table for every league and season (3 points for a win, 1 for a draw).
CREATE OR REPLACE VIEW standings AS
WITH totals AS (
    SELECT league, season, team,
           COUNT(*)                                        AS played,
           SUM(CASE WHEN goals_for > goals_against THEN 1 ELSE 0 END) AS won,
           SUM(CASE WHEN goals_for = goals_against THEN 1 ELSE 0 END) AS drawn,
           SUM(CASE WHEN goals_for < goals_against THEN 1 ELSE 0 END) AS lost,
           SUM(goals_for)                                  AS goals_for,
           SUM(goals_against)                              AS goals_against
    FROM team_matches
    GROUP BY league, season, team
)
SELECT league, season,
       RANK() OVER (PARTITION BY league, season
                    ORDER BY won * 3 + drawn DESC, goals_for - goals_against DESC, goals_for DESC) AS position,
       team, played, won, drawn, lost, goals_for, goals_against,
       goals_for - goals_against AS goal_difference,
       won * 3 + drawn           AS points
FROM totals;
