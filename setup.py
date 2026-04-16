from setuptools import setup, find_packages, find_namespace_packages

setup(
    name='support-py-utils',
    version='2026.04.03.1',
    packages=find_namespace_packages(where='src/', exclude=['tests']),
    package_dir={"": "src"},
    include_package_data=True,
    install_requires=['requests', 'python-dotenv', 'zdesk', 'atlassian-python-api', 'flask', 'certifi', 'python-on-whales', 'ripgrepy', 'ripgrep'],
    entry_points={'console_scripts': [
        'nemo=sonar.cli.nemo.main:main'
    ],
    }
)
