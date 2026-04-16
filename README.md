# support-py-utils

A collections of python apps, scripts, and utility libraries for the suppor team.

## Table of Contents

- [nemo](#nemo)
  - [Quickstart](#quickstart)
- [nemo dl](#nemo-dl)
  - [Filter attachment downloads with RegEx](#filter-attachment-downloads-with-regex)
  - [Download all sifs for an org](#download-all-sifs-for-an-org)
- [nemo dockersq](#nemo-dockersq)
- [nemo cve](#nemo-cve)
- [nemo run](#nemo-run)
- [Running Tests](#running-tests)
  - [Run All Tests](#run-all-tests)
  - [Run Specific Test Modules](#run-specific-test-modules)
  - [Test Coverage](#test-coverage)
- [Troubleshooting](#troubleshooting)
  - [Git permission denied error](#git-permission-denied-error)
  - [SSL error](#ssl-error)

## nemo

The support team CLI.

### Quickstart

Install with [pipx](https://pipx.pypa.io/stable/installation/).

```bash
pipx install git+ssh://git@github.com/SonarSource/support-py-utils.git
```

Having issues with installation or getting started? See [QUICKSTART_TROUBLESHOOTING.md](QUICKSTART_TROUBLESHOOTING.md) for common problems and solutions.

Download ticket attachments.

```bash
nemo dl 62008 --dir ~/Downloads
```

Create and start SonarQube enterprise with postgres in docker.

```bash
nemo dockersq start enterprise postgres
```

Create and start SonarQube Enterprise built from a specific JFrog artifact.

```bash
nemo dockersq start --sq_version 2026.2.0.121052 --jfrog_token $JFROG_TOKEN
```

Search for CVE alerts in `SonarSource-alerts-report.json`.

```bash
# search by CVE
nemo cve CVE-2025-49146

# search a list of CVEs in a file
nemo cves.txt --report ~/Desktop/SonarSource-alerts-report.json

# search a zendesk ticket
nemo cve 62585

# specify path to report
nemo cve 62585 --report ~/Desktop/SonarSource-alerts-report.json
```

Run scripts in the `support-py-utils/scripts` directory.

```bash
# list scripts to run
nemo run ls

# run script to find long running tasks in ce.log
nemo run parse_ce ~/Downloads/ce.log
```

## nemo dl

### Filter attachment downloads with RegEx

```bash
nemo dl "organization:\"ACME Co\" -tags:jsm_migrated" --type search --regex .*support-info-.*json --flat
```

### Download all sifs for an org

```bash
nemo dl "ACME Co" --type sifs --flat
```

## nemo dockersq

Create and manage SonarQube instances with Docker.

For detailed documentation, see [DOCKERSQ.md](DOCKERSQ.md).

Quick examples:

```bash
# sonarqube:enterprise with postgres db
nemo dockersq start enterprise postgres

# sonarqube:enterprise with mssql (see DOCKERSQ.md for macOS Docker engine setup)
nemo dockersq start enterprise mssql

# sonarqube:enterprise with oracle
nemo dockersq start enterprise oracle

# build a specific enterprise version from JFrog
nemo dockersq start --sq_version 2026.2.0.121052 --jfrog_token $JFROG_TOKEN

# start with Keycloak SAML SSO
nemo dockersq start enterprise postgres --keycloak
```

## nemo cve

```
usage: nemo cve [cves|ticket_ids|paths]

search mend alerts-report.json for CVEs

positional arguments:
  params           cves,txt files, or tickets containing cves

options:
  -h, --help       show this help message and exit
  --report REPORT  mend alerts report json export file
```

```bash
# search by CVE
nemo cve CVE-2025-49146

# search a list of CVEs in a file
nemo cves.txt --report ~/Desktop/SonarSource-alerts-report.json

# search a zendesk ticket
nemo cve 62585

# specify path to report
nemo cve 62585 --report ~/Desktop/SonarSource-alerts-report.json
```

## nemo run

```bash
usage: nemo run [SCRIPT] [PARAMS...]

run scripts in sonar.scripts

positional arguments:
  script      script to run (ex: list)
  params      cves,txt files, or tickets containing cves

options:
  -h, --help  show this help message and exit
```

List available scripts to run.

```bash
nemo run ls
```

## Running Tests

This project includes comprehensive unit tests for various nemo functionalities.

### Run All Tests

```bash
~/.local/pipx/venvs/support-py-utils/bin/python -m unittest discover -s tests -p 'test_*.py' -v
```

### Run Specific Test Modules

```bash
# Test nemo dockersq functionality (37 tests)
~/.local/pipx/venvs/support-py-utils/bin/python -m unittest tests/test_nemo_dockersq.py -v

# Test nemo dl functionality
~/.local/pipx/venvs/support-py-utils/bin/python -m unittest tests/test_nemo_dl.py -v

# Test nemo main CLI
~/.local/pipx/venvs/support-py-utils/bin/python -m unittest tests/test_nemo_main.py -v

# Test nemo scan functionality
~/.local/pipx/venvs/support-py-utils/bin/python -m unittest tests/test_nemo_scan.py -v

# Test utility modules
~/.local/pipx/venvs/support-py-utils/bin/python -m unittest tests/test_utils_api.py -v
~/.local/pipx/venvs/support-py-utils/bin/python -m unittest tests/test_utils_file.py -v
```

### Test Coverage

The test suite covers:

- **nemo dockersq**: Configuration, database setup (H2, PostgreSQL, MSSQL, Oracle), Nginx, Keycloak/SAML, JFrog builds
- **nemo dl**: Ticket attachment downloads
- **nemo main**: CLI argument parsing and command routing
- **nemo scan**: Code scanning functionality
- **utils**: API wrappers, file operations, data handling
- **scripts**: Zendesk migration and download utilities

## Troubleshooting

### Git permission denied error

If you get a permission denied error like below when you run `pipx install`, [generate an SSH key and add it to your ssh-agent](https://docs.github.com/en/authentication/connecting-to-github-with-ssh/generating-a-new-ssh-key-and-adding-it-to-the-ssh-agent); then, try `pipx install` again.

```
support-tools git:(master) pipx install git+ssh://git@github.com/SonarSource/support-py-utils.git
  error: subprocess-exited-with-error
  
  × git clone --filter=blob:none --quiet 'ssh://****@github.com/SonarSource/support-py-utils.git' /private/var/folders/mx/23_6sv1x53xf8fy97hsbm9b00000gq/T/pip-req-build-kgh_fzzi did not run successfully.
  │ exit code: 128
  ╰─> [5 lines of output]
      git@github.com: Permission denied (publickey).
      fatal: Could not read from remote repository.
```

Alternatively, you download the zip, cd into `support-py-utils`, and then `pipx install .`.

### SSL error

If you get an SSL error, add the Sonar traffic inspection cert to nemo's python env certifi bundle.

1. Download the [CloudFlare](https://xtranet-sonarsource.atlassian.net/wiki/spaces/HELPDESK/pages/4014178346/CloudFlare+Traffic+Inspection+Certificate) cert.
2. Append the cert to nemo's python env certifi bundle (example below).
3. Verify the cert was added correctly (example below).

```bash
# append CloudFlare cert
cat Sonar-CloudFlare-Inspection-Cert.crt >> $(nemo certifi)

# verify cert added correctly
nemo certifi --contents
```
