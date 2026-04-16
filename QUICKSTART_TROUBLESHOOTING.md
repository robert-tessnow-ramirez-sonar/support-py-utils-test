# Quickstart Troubleshooting

This guide covers common issues you might encounter when installing and getting started with nemo.

## ERROR: Host key verification failed

You must authorize your SSH Key since we enforce SAML SSO authentication.

If you don't have an SSH Key set up, follow these steps:
1. Add GitHub to known hosts: `ssh-keyscan -t rsa github.com >> ~/.ssh/known_hosts`
2. Generate a key (press Enter and choose default values at the prompts): `ssh-keygen -t ed25519 -C "your_email@example.com"`
3. Output and copy your SSH key: `cat ~/.ssh/id_ed25519.pub`
4. Go to GitHub profile icon -> Settings -> SSH and GPG keys -> New SSH key
5. Give a title/name for your SSH Key, ensure it says "Authentication Key" for Key type, and paste the key. Add the SSH Key.
6. IMPORTANT! From the SSH keys page, click on the "Configure SSO" drop-down menu and select SonarSource organization to authorize the key.
7. Follow the prompts to authorize your SSH Key.
8. Once you have returned to the SSH key page, select the "Configure SSO" drop-down menu for your SSH key to verify the SSH key is authorized (it says "Deauthorize").


Example of error:
```
$ pipx install git+ssh://git@github.com/SonarSource/support-py-utils.git
  error: subprocess-exited-with-error
  
  × git clone --filter=blob:none --quiet 'ssh://****@github.com/SonarSource/support-py-utils.git' /tmp/pip-req-build-jrtexxma did not run successfully.
  │ exit code: 128
  ╰─> [5 lines of output]
      Host key verification failed.
      fatal: Could not read from remote repository.
      
      Please make sure you have the correct access rights
      and the repository exists.
      [end of output]
  
  note: This error originates from a subprocess, and is likely not a problem with pip.
ERROR: Failed to build 'git+ssh://****@github.com/SonarSource/support-py-utils.git' when git clone --filter=blob:none --quiet 'ssh://****@github.com/sonarsource/support-py-utils.git' /tmp/pip-req-build-jrtexxma
Cannot determine package name from spec 'git+ssh://git@github.com/SonarSource/support-py-utils.git'. Check package spec for errors.
```

## ERROR: The 'SonarSource' organization has enabled or enforced SAML SSO
See "ERROR: Host key verification failed." You need to ensure the SSH Key is authorized by configuring the SSO for SonarSource.

Example of error:
```
$ pipx install git+ssh://git@github.com/SonarSource/support-py-utils.git
  error: subprocess-exited-with-error
  
  × git clone --filter=blob:none --quiet 'ssh://****@github.com/SonarSource/support-py-utils.git' /private/var/folders/8l/7cfrlysx2v9byfz0d25j1jvc0000gq/T/pip-req-build-wm3ukmjw did not run successfully.
  │ exit code: 128
  ╰─> [8 lines of output]
      ERROR: The 'SonarSource' organization has enabled or enforced SAML SSO.
      To access this repository, you must use the HTTPS remote with a personal access token or SSH with an SSH key and passphrase that has been authorized for this organization.
      Visit https://docs.github.com/articles/authenticating-to-a-github-organization-with-saml-single-sign-on/ for more information.
      
      fatal: Could not read from remote repository.
      
      Please make sure you have the correct access rights
      and the repository exists.
      [end of output]
  
  note: This error originates from a subprocess, and is likely not a problem with pip.
```

## ERROR: GitHub PAT XXXXXXX@github.com: Permission denied (publickey)

Don't use PAT method. Try ensuring your SSH key has authorized SonarSource organization. See "ERROR: Host key verification failed."

Example of error:
```
$ pipx install git+ssh://ghp_XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX@github.com/SonarSource/support-py-utils.git
  error: subprocess-exited-with-error
  
  × git clone --filter=blob:none --quiet 'ssh://****@github.com/SonarSource/support-py-utils.git' /private/var/folders/8l/7cfrlysx2v9byfz0d25j1jvc0000gq/T/pip-req-build-lp7lmhx7 did not run successfully.
  │ exit code: 128
  ╰─> [5 lines of output]
      ghp_XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX@github.com: Permission denied (publickey).
      fatal: Could not read from remote repository.
      
      Please make sure you have the correct access rights
      and the repository exists.
      [end of output]
...
```

## ERROR: Could not find a version that satisfies the requirement setuptools>=40.8.0

Run the modified command to install the package while allowing access to PyPI for core dependencies.
```
pipx install --pip-args="--extra-index-url https://pypi.org/simple" git+ssh://git@github.com/SonarSource/support-py-utils.git
```

Example of error:
```
$ pipx install git+ssh://git@github.com/SonarSource/support-py-utils.git 
  error: subprocess-exited-with-error
  
  × pip subprocess to install build dependencies did not run successfully.
  │ exit code: 1
  ╰─> [3 lines of output]
      Looking in indexes: https://username:****@repox.jfrog.io/repox/api/pypi/sonarsource-pypi/simple
      ERROR: Could not find a version that satisfies the requirement setuptools>=40.8.0 (from versions: none)
      ERROR: No matching distribution found for setuptools>=40.8.0
      [end of output]
...
```

## ERROR: outdated nemo version

Ensure you are on the right branch and update the nemo version:
```
cd ~/support-py-utils
git pull
pipx install --editable . --force
```
