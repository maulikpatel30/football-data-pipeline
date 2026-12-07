-- One row per team per played match: the base for standings and form.
CREATE OR REPLACE VIEW team_matches AS
SELECT match_id, league, season, match_date, home_team AS team, away_team AS opponent, 'home' AS venue,
       home_goals AS goals_for, away_goals AS goals_against
FROM matches WHERE status = 'played'
UNION ALL
SELECT match_id, league, season, match_date, away_team, home_team, 'away',
       away_goals, home_goals
FROM matches WHERE status = 'played';
