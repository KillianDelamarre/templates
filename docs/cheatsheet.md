# Commands everyone forgets

## Git

| To | Run |
|---|---|
| Undo changes to a file that aren't committed | `git restore FILE` |
| Take a file out of the next commit | `git restore --staged FILE` |
| Change the last commit's message (before pushing) | `git commit --amend` |
| Undo the last commit, but keep the changes | `git reset --soft HEAD~1` |
| Undo a commit that's already pushed | `git revert COMMIT` |
| Put changes aside, and bring them back | `git stash -u`, then `git stash pop` |
| Find who changed a line, and when | `git blame FILE` |
| Find when some text was added or removed | `git log -S "text" --oneline` |
| See a file as it was | `git show COMMIT:path/to/file` |
| Find a commit you lost | `git reflog` |

## Docker

| To | Run |
|---|---|
| Start, and see the messages | `docker compose up -d`, then `docker compose logs -f` |
| Open a terminal in a running service | `docker compose exec NAME sh` |
| Rebuild after changing code | `docker compose up -d --build` |
| See what uses disk space | `docker system df` |
| Free space from unused images | `docker image prune -a` |
| Stop everything in this project | `docker compose down` (`--volumes` also **deletes its data**) |

## Postgres

| To | Run |
|---|---|
| Connect | `psql "postgresql://user:password@host:5432/name"` |
| List databases, tables, or a table's columns | `\l`, `\dt`, `\d TABLE` |
| Show wide rows properly | `\x auto` |
| Save a result to a file | `\copy (select ...) to 'out.csv' csv header` |
| Back up, then restore | `pg_dump -Fc NAME > b.dump`, then `pg_restore -d NAME --clean --if-exists b.dump` |
| See what's running now | `select pid, state, query from pg_stat_activity;` |
| See why a query is slow | `explain (analyze, buffers) select ...` |

## SQL

```sql
-- The newest row for each customer
select * from (
  select *, row_number() over (partition by customer_id order by created_at desc) as n from orders
) as ranked where n = 1;

-- A running total
select day, sum(amount) over (order by day) as total from daily;

-- Each month compared with the one before
select month, revenue, revenue - lag(revenue) over (order by month) as change from monthly;

-- Values that appear more than once
select email, count(*) from users group by email having count(*) > 1;

-- Add a row, or update it if it exists (Postgres)
insert into prices (id, price) values (1, 9.5) on conflict (id) do update set price = excluded.price;

-- Rows in one table that are missing from another
select * from customers c where not exists (select 1 from orders o where o.customer_id = c.id);
```

## Linux

| To | Run |
|---|---|
| See what uses disk space here | `du -sh * \| sort -h` |
| See free disk space and memory | `df -h`, `free -h` |
| Find what uses a port | `sudo ss -ltnp \| grep :8000` (on a Mac: `lsof -i :8000`) |
| Find files by name, or by what's in them | `find . -name "*.csv"`, `grep -rn "text" .` |
| Follow a service's messages | `journalctl -u NAME -f` |
| Restart a service | `sudo systemctl restart NAME` |
| Copy a folder to a server | `rsync -av folder/ user@server:/path/` |
| Use a server's private port here | `ssh -L 5432:localhost:5432 user@server` |
| Make a random password | `openssl rand -hex 24` |

## Python with uv

| To | Run |
|---|---|
| Add or remove a package | `uv add NAME`, `uv remove NAME` |
| Run something in the project | `uv run python file.py` |
| Update every package | `uv lock --upgrade && uv sync` |
| Try a package without installing it | `uv run --with NAME python` |
