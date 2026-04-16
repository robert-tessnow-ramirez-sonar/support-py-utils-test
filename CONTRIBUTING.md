## Installation

After cloning the repo, install with pip `--no-cache-dir -e` options to install in editable mode with no caching.

```bash
cd support-py-utils
python -m venv .venv
source .venv/bin/activate
pip install --no-cache-dir -e .
```

### Note
* `--no-cache-dir -e` is important because it ensures that any changes you make to the source code are immediately reflected when you run the package, without needing to reinstall it.
* Be sure to `source .venv/bin/activate` to enter the virtual environment each time you open a new terminal to work on the project.
* Run `deactivate` to exit the virtual environment.

## Testing

Run tests with `unittest`.

```bash
python -m unittest -v
```

> ### Note
> * Be sure to run tests from the root directory of the project.
> * Run tests before making your pull request to ensure that your changes don't break existing functionality.


## Creating scripts

The simplest way to contribute is to add a script. To do so, copy the `hello_world.py` script in `src/sonar/scripts/`.

```bash
# copy hello_world script
cp src/sonar/scripts/hello_world.py src/sonar/scripts/my_script.py
```

Scripts in `src/sonar/scripts/` can be run with the `nemo run` command.

```bash
# run my_script without args (should print usage message)
nemo run my_script

# run my_script with args (should print args)
nemo run my_script arg1 arg2
```

You can also run scripts directly with python.

```bash
python -m sonar.scripts.my_script
```

Use `nemo run ls` to show a list of scripts.

```bash
# show a list of available scripts and their doc strings
nemo run ls
```

### Context

The idea behind scripts is that they give us a way to quickly develop and share useful tools without having to spend a lot of time designing a user interface. They are a good way to 'beta test' our ideas before incorporating them into more formal CLIs; and, by isolating the core logic in a script, we can more easily change the CLI in the future (for example, swapping out `argparse` with `click`). Anyone can contribute scripts, and we should contribute scripts liberally and without worrying too much about design or polish.

> ### Note
> * Be sure to edit your script's [docstring](https://www.geeksforgeeks.org/python/python-docstrings/) to explain what your script does.
> * The first line of a script's docstring is shown when running `nemo run ls`.
> * You can exclude a script from `nemo run ls` by adding it to `excluded_scripts` in `src/sonar/scripts/list.py` 

## Adding a subcommand to nemo

Once you've created a script and tested it, you may want to add it as a subcommand to the `nemo` CLI. The example terminal commands below show how you can do add a new subcommand called `mycommand` to nemo using the `hello_world.py` script as a template.

```bash
# copy hello_world example subparser and name it nemo_mycommand.py
cp src/sonar/cli/nemo/parsers/hello_world.py src/sonar/cli/nemo/parsers/nemo_mycommand.py

# add nemo_mycommand to the nemo.parsers module imports
echo -e "\nfrom . import nemo_mycommand" >> src/sonar/cli/nemo/parsers/__init__.py

# test out your command
nemo mycommand --arg1 foo --arg2 bar
```

Now, all you need to do is edit `nemo_mycommand.py` to import your script, define any arguments your command needs, and create a function that calls your script's main function with the parsed arguments. See the comments in `nemo_mycommand.py` for more details.

## Creating a Zendesk Flask app

In `src/sonar/scripts/zendesk/flask_hello_world.py`, is an example flask app that shows how you can pull down ticket data from Zendesk and display it in a simple web app. You can use this as a template to create your own flask apps that interact with Zendesk (like a reporting dashboard, for example).

Use the command below to start the flask app.

```bash
nemo run zendesk.flask_hello_world
```

Then browse to http://127.0.0.1:5000. 

## Working with non-python files

### Data files

To include a non-python file (also known as a '[data file](https://setuptools.pypa.io/en/latest/userguide/datafiles.html)') and reference it in your script or subcommand, follow the steps below.
1. Add the file to `src/sonar/data/`.
1. `include` the file in `MANIFEST.in`.
1. Use `sonar.utils.paths.package_data(filename)` helper to get the path to the file in your script or subcommand.

### Package binaries

It is possible to include executable binaries as a python package dependency. For example, `nemo scan` uses a pypi distribution of `ripgrep` that gets installed on the user's system when the package is installed (because it is in `install_requires` in `setup.py`). You can use the helper `sonar.utils.paths.package_binary(filename)` to get the path to a binary installed with the package. For an example, see `nemo_scan.py` in `src/sonar/cli/nemo/parsers/`.

> ### Note
> * The reason we need `sonar.utils.paths.package_data()` is because we don't know where the package will be installed on the user's system. This helper uses `importlib.resources` to get the correct path to the data file regardless of where the package is installed.

## Contributing to `utils/`

The `sonar.utils` module contains sub-modules with useful helper functions that are used throughout the package. If you find yourself needing the same code in multiple places, consider adding it to `sonar.utils`. Also, feel free to practice 'clean as you code' and refactor existing code in the package to use helper functions in `sonar.utils` where appropriate.

## Directory structure

```bash
.
├── setup.py                                  # python setup.py (makes scripts an installable package)
├── MANIFEST.in                               # defines data files to include in the package
├── src                                       # source code is in here
│   ├── sonar                                 # root namespace module
│   │   ├── cli                               # namespace module containing command-line interfaces
│   │   │   └── nemo.py                       # the support team CLI, nemo
│   │   ├── scripts                           # namespace module containing stand-alone scripts
│   │   │   ├── dockersq                      # module containing dockersq scripts
│   │   │   │   ├── data                      # non .py files to include with package (defined in MANIFEST.ini)
│   │   │   │   │   ├── create-pg-database.sh # bash script used by db_client service in postgresql.yml
│   │   │   │   │   ├── dockersq.env          # default env_file used by sq service in h2.yml
│   │   │   │   │   ├── PgClientDockerfile    # custom dockerfile to create pgclient image for running psql commands
│   │   │   │   │   ├── postgresql.yml        # compose file for postgresql specific props (merged with h2.yml)
│   │   │   │   │   └── h2.yml                # compose file for shared sq props
│   │   │   │   └── start.py                  # main entry point script for dockersq
```

## Resources
### nemo dockersq
* [python-on-whales](https://docs.docker.com/compose/how-tos/multiple-compose-files/merge/) - python package nemo uses to interact with docker.
* [Merge Compose files](https://docs.docker.com/compose/how-tos/multiple-compose-files/merge/) - how docker handles merging multiple compose files.

### nemo scan
* [ripgrep](https://pypi.org/project/ripgrep/) - pypi distribution of ripgrep.
* [ripgrepy](https://github.com/securisec/ripgrepy) - python package providing interface for ripgrep.



 