# EV Charging Map of Serbia

A web application that shows electric vehicle chargers in Serbia on an interactive map, with search by town.
The data comes from [Open Charge Map](https://openchargemap.org) (OCM).

Project done as part of the course "Development in cloud environment". It runs locally on
[MiniStack](https://github.com/ministackorg/ministack), an AWS emulator, so no AWS account is needed.

![Architecture](docs/architecture.png)

## Requirements

- **Docker** with Compose v2 (check with `docker compose version`)
- **Chrome or Firefox** (Safari does not open `*.localhost` addresses)
- **A free OCM API key**: sign in at https://openchargemap.org, then
  *My Profile* → *My Apps* → *Register an application*

Node.js, npm, Python and the AWS CLI do not need to be installed: everything runs in containers.
Ports 4566 and 4577 must be free.

## First-time setup

1. Clone the repository and enter its folder:

   ```sh
   git clone https://github.com/vid363/rvt-matf26-charging-map.git
   cd rvt-matf26-charging-map
   ```

2. Create `.env` from the template and replace `*` with your OCM API key:

   ```sh
   cp .env.example .env
   ```

   `.env` is in `.gitignore`. Never commit the key.

3. Install the npm packages (`deprecated` and `vulnerabilities` warnings are expected):

   ```sh
   ./bin/npm install
   ```

## Running the project

1. Start MiniStack and StackDeck:

   ```sh
   ./manage.sh env up
   ```

2. Deploy the table, Lambda functions, API and S3 bucket:

   ```sh
   ./manage.sh deploy
   ```

3. Download the chargers into the database. This also happens automatically every 5 minutes, but running it
   now means you do not have to wait for the first time:

   ```sh
   ./manage.sh invoke syncChargers
   ```

4. Upload the web page to the S3 bucket:

   ```sh
   ./manage.sh upload
   ```

5. Print the addresses, then open the one marked `Page` in the browser:

   ```sh
   ./manage.sh url
   ```

Or all of it with one command, starting from a clean environment:

```sh
./manage.sh env restart && ./manage.sh deploy && ./manage.sh invoke syncChargers && ./manage.sh upload && ./manage.sh url
```

MiniStack keeps everything in memory. After `env down` or `env restart`, repeat all the steps above. The API
also gets a new address, so use the new link from `./manage.sh url`.

## After making changes

| Changed | Run |
|---|---|
| `functions/`, `serverless.yml` or `.env` | `./manage.sh deploy` |
| `web/` | `./manage.sh upload`, then reload the page with Ctrl+Shift+R |

## Commands

| Command | What it does |
|---|---|
| `./manage.sh env up` / `down` / `restart` | Starts / stops / restarts MiniStack and StackDeck |
| `./manage.sh deploy` | Deploys everything from `serverless.yml` |
| `./manage.sh invoke <function>` | Runs a Lambda function (`syncChargers` or `getChargers`) |
| `./manage.sh upload` | Uploads `web/` to the S3 bucket |
| `./manage.sh url` | Prints the API and page addresses |
| `./bin/npm run logs -- <function>` | Shows the function's logs |

StackDeck, a web console similar to the AWS Console, is at http://localhost:4577.

## Troubleshooting

| Problem | Solution |
|---|---|
| `port is already allocated` | Another program, or MiniStack from another folder, is using port 4566 or 4577. Stop it |
| `Variables resolution errored ... env:OCM_API_KEY` | `.env` is missing or has no `OCM_API_KEY` |
| `Prikazano 0 punjača` for every town | The table is empty. Run `./manage.sh invoke syncChargers` |
| `Failed to fetch` or a CORS error on the page | The API address is probably old. Open the link from `./manage.sh url` |
