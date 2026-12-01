# UNC football data

Public data from goheels.com (UNC Athletics), 2022 to 2026, collected by the author's earlier project
[ApolloDATA785](https://github.com/willmaticQAI/ApolloDATA785) with a scraper that honors robots.txt
and its crawl delay. Cite goheels.com when you use it. This repository is an unofficial student project
and is not affiliated with UNC Athletics.

| Folder | File type | Contents | Used as |
|---|---|---|---|
| `json/` | JSON | rosters, schedules and results, team and game stats, season stat tables (2022 to 2026) | roster, schedule and team-stat records |
| `markdown/` | Markdown | season stat leaders (top performers per category) and the coaching staff | stat-leader and coaching-staff records |
| `boxscores/` | JSON | 60 game box scores (scoring by quarter, leaders, team totals, player lines) | box-score records |
| `csv/` | CSV | 8,449 UNC play-by-play rows parsed from the box scores | play-by-play records |
| `synthetic/` | Markdown | two fabricated documents, one `internal` and one `restricted`, labeled SYNTHETIC | access-control tests |

Nothing here is private: rosters list names, positions, class years, heights, weights, hometowns and
high schools exactly as UNC publishes them. No medical, academic or contact information is included.
The two synthetic files are invented and exist only to test role-based access.
