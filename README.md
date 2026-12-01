# Community detection in Mastodon follower networks

Code for my bachelor's thesis at Comenius University in Bratislava. The scripts
collect follower networks from three Mastodon instances (musicworld.social,
ioc.exchange and hostux.social) through the Mastodon API, turn them into node and
edge lists, and look for communities with three algorithms: label propagation,
Louvain and Leiden. The results can be opened and coloured by community in
[Cytoscape](https://cytoscape.org/).

## Pipeline

| Step | Script | Reads | Writes |
|------|--------|-------|--------|
| 1. Collect data | `mastodon_data_gatherer.py` | Mastodon API | `data/network_data-<instance>.json`, `program.log` |
| 2. Build edges | `create_edges.py` | `data/network_data-<instance>.json` | `data/<instance>-edges.csv` |
| 3. Build nodes | `create_nodes.py` | `data/network_data-<instance>.json` | `data/<instance>-nodes.csv` |
| 4. Find communities | `community_detection.py` | `data/<instance>-edges.csv` | adds columns to `data/<instance>-nodes.csv` |

`<instance>` is the instance's host with dots replaced by underscores, for example
`hostux_social`.

1. **Collect data.** For each instance, the gatherer starts from the account
   that owns the access token and fetches who it follows and who follows it. The
   accounts it finds are fetched in turn, down to three levels from the start
   account. Each list is capped at about 1000 accounts. The instances run in
   parallel, one process each. Progress is saved to the JSON file every 50
   accounts, and requests are slowed down to respect the API rate limits.
2. **Build edges.** One row per follow, `source,target`, meaning *source follows
   target*. Duplicate follows are written once.
3. **Build nodes.** One row per account, `name,instance`. Accounts from other
   instances keep their full `user@host` name.
4. **Find communities.** Builds a directed graph from the edges and adds the
   columns `label_prop`, `louvain` and `leiden` to the nodes CSV, each holding a
   community number. Label propagation and Louvain ignore edge direction;
   Leiden uses the directed graph. A node with no edges gets `-1`. Louvain and Leiden are randomised, so
   community numbers can change between runs. By default the script processes
   `hostux_social`; change the file names at the bottom of the script for another
   instance.

## Setup

Tested with Python 3.12. From the repository root:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

(On Linux or macOS: `python3 -m venv .venv`, `source .venv/bin/activate`.)

### Access tokens

Only the data collection step needs the Mastodon API. It needs one access token
per instance. To create one, log in to the instance and go to
**Preferences → Development → New application**; read access (the
`read:accounts` scope) is enough.

The tokens are read from environment variables named `MASTODON_TOKEN_` plus the
instance's host in upper case, with dots replaced by underscores:

```
MASTODON_TOKEN_MUSICWORLD_SOCIAL
MASTODON_TOKEN_IOC_EXCHANGE
MASTODON_TOKEN_HOSTUX_SOCIAL
```

The easiest way is a `.env` file in the repository root, which the gatherer loads
automatically. Variables already set in the environment take precedence.

```powershell
Copy-Item .env.example .env
```

Then fill in the values in `.env`. The file is in `.gitignore` and must never be
committed. If a token is missing, the gatherer stops before making any request
and names the missing variables.

## Running

Run every script from the repository root, in this order:

```powershell
python mastodon_data_gatherer.py
python create_edges.py
python create_nodes.py
python community_detection.py
```

Steps 2 and 3 are independent of each other; step 4 needs both. Data collection
can take a long time, and its log is written to `program.log`.

To use other instances, edit `INSTANCES` in `consts_and_methods.py`, add a token
variable for each new instance, and update the instance names at the bottom of
`create_edges.py`, `create_nodes.py` and `community_detection.py`.

## Tests

The tests need no network access and no tokens: they use small made-up inputs
and temporary files, and any attempt to open a network connection makes the test
fail.

```powershell
pip install -r requirements-dev.txt
pytest
```

They also run on GitHub Actions on every push.

## Viewing the results in Cytoscape

1. **File → Import → Network from File…** and choose `data/<instance>-edges.csv`.
   Set `source` as the source node and `target` as the target node.
2. **File → Import → Table from File…** and choose `data/<instance>-nodes.csv`.
   Import it as node attributes, with `name` as the key column.
3. In the **Style** panel, set **Fill Color** to a *Discrete Mapping* on
   `label_prop`, `louvain` or `leiden` to colour the nodes by community.

## Data

The `data/` folder is not in the repository, because it contains real account
information collected from the instances. Run the pipeline to create it.

## Project structure

```
consts_and_methods.py       settings (instances, data folder), token loading, API helpers
mastodon_data_gatherer.py   step 1: collect follower networks
create_edges.py             step 2: edge list
create_nodes.py             step 3: node list
community_detection.py      step 4: label propagation, Louvain, Leiden
tests/                      offline pytest tests
.env.example                template for the access tokens
```

## Poznámka (Slovensky)

Tento repozitár obsahuje kód k mojej bakalárskej práci na Univerzite Komenského
v Bratislave. Skripty zbierajú siete sledovateľov z vybraných inštancií
Mastodonu, vytvárajú z nich zoznamy uzlov a hrán a hľadajú v nich komunity
(label propagation, Louvain, Leiden). Výsledky sa dajú zobraziť v programe
Cytoscape. Postup spustenia je popísaný vyššie.
