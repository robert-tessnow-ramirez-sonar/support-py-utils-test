"""Tests for nemo dockersq functionality

This module contains comprehensive unit tests for the nemo dockersq commands.

Coverage includes:
- DockerSqConfig: Configuration loading from environment and dotenv files
- Database service mapping: postgres, mssql, oracle, h2
- Database name conversion from tags
- File path resolution and validation
- Nginx configuration with custom certs
- Keycloak/SAML configuration
- JFrog version resolution and building
- Docker compose file list construction (_build_compose_files)
- Docker compose environment variable setup
- start_sq service list construction
- nuke --yes flag (skip confirmation)
- Parser tag/DB positional argument disambiguation
- Enterprise license fetch and activation (api/editions/set_license)
- Integration tests for main() function with various configurations

To run these tests:
    # Using the pipx installed environment
    ~/.local/pipx/venvs/support-py-utils/bin/python -m unittest tests/test_nemo_dockersq.py -v

    # Run all tests
    ~/.local/pipx/venvs/support-py-utils/bin/python -m unittest discover -s tests -p 'test_*.py' -v
"""
import unittest
import os
import json
import re
import requests
from argparse import Namespace
from unittest.mock import patch, MagicMock, call
from sonar.scripts.dockersq import start
from sonar.utils.dockersq import (
    DockerSqConfig,
    dbname_from_container,
    docker_installed,
    nuke,
)
from sonar.cli.nemo.parsers.nemo_dockersq import dockersq_start_func


class TestDockerSqConfig(unittest.TestCase):
    """Test DockerSqConfig configuration loading"""

    def test_config_init(self):
        """Test DockerSqConfig initialization"""
        config = DockerSqConfig(ca_cert='/path/to/cert.crt')
        self.assertEqual(config.ca_cert, '/path/to/cert.crt')

    def test_config_init_empty(self):
        """Test DockerSqConfig initialization with no args"""
        config = DockerSqConfig()
        self.assertIsNone(config.ca_cert)

    @patch.dict(os.environ, {'DOCKERSQ_CA_CERT': '/env/cert.crt'})
    def test_config_from_os_environ(self):
        """Test loading config from environment variables"""
        config = DockerSqConfig().from_os_environ('DOCKERSQ')
        self.assertEqual(config.ca_cert, '/env/cert.crt')


class TestStartModule(unittest.TestCase):
    """Test start.py module functions"""

    def test_db_server_service_for_postgres(self):
        """Test db_server_service_for returns postgresql for postgres"""
        self.assertEqual(start.db_server_service_for('postgres'), 'postgresql')
        self.assertEqual(start.db_server_service_for('postgres:15'), 'postgresql')
        self.assertEqual(start.db_server_service_for('pg'), 'postgresql')

    def test_db_server_service_for_mssql(self):
        """Test db_server_service_for returns sqlserver for mssql"""
        self.assertEqual(start.db_server_service_for('mssql'), 'sqlserver')
        self.assertEqual(start.db_server_service_for('sqlserver'), 'sqlserver')

    def test_db_server_service_for_oracle(self):
        """Test db_server_service_for returns oracle for oracle"""
        self.assertEqual(start.db_server_service_for('oracle'), 'oracle')

    def test_db_server_service_for_none(self):
        """Test db_server_service_for returns None for h2"""
        self.assertIsNone(start.db_server_service_for('h2'))
        self.assertIsNone(start.db_server_service_for(''))
        self.assertIsNone(start.db_server_service_for(None))

    def test_dockersq_db_info_h2(self):
        info = start.dockersq_db_info(None, None, 'h2')
        self.assertEqual(info['vendor'], 'H2 (embedded in SonarQube container)')
        self.assertIsNone(info['resolved_tag'])
        self.assertIsNone(info['compose_db_image'])
        self.assertEqual(info['cli_db_argument'], 'h2')
        self.assertEqual(
            start.format_dockersq_db_info_line(info),
            'Dockersq database: H2 (embedded in SonarQube container)',
        )

    def test_dockersq_db_info_postgres_with_and_without_tag(self):
        info_default = start.dockersq_db_info('postgresql', None, 'postgres')
        self.assertEqual(info_default['resolved_tag'], '16')
        self.assertEqual(info_default['compose_db_image'], 'postgres:16')
        self.assertEqual(
            start.format_dockersq_db_info_line(info_default),
            'Dockersq database: PostgreSQL | CLI db argument: postgres | Compose db image: postgres:16',
        )
        info15 = start.dockersq_db_info('postgresql', '15', 'postgres:15')
        self.assertEqual(info15['resolved_tag'], '15')
        self.assertEqual(info15['compose_db_image'], 'postgres:15')
        self.assertEqual(
            start.format_dockersq_db_info_line(info15),
            'Dockersq database: PostgreSQL | CLI db argument: postgres:15 | Compose db image: postgres:15',
        )

    def test_dockersq_db_info_mssql_suffix_latest(self):
        info_def = start.dockersq_db_info('sqlserver', None, 'mssql')
        self.assertEqual(info_def['resolved_tag'], '2022')
        self.assertEqual(
            info_def['compose_db_image'],
            'mcr.microsoft.com/mssql/server:2022-latest',
        )
        info19 = start.dockersq_db_info('sqlserver', '2019', 'mssql:2019')
        self.assertEqual(
            info19['compose_db_image'],
            'mcr.microsoft.com/mssql/server:2019-latest',
        )

    def test_dockersq_db_info_oracle_custom_image_path(self):
        info = start.dockersq_db_info(
            'oracle', '23-slim', 'gvenzl/oracle-free:23-slim'
        )
        self.assertEqual(info['resolved_tag'], '23-slim')
        self.assertEqual(info['compose_db_image'], 'gvenzl/oracle-free:23-slim')
        info_full = start.dockersq_db_info('oracle', '23-full', 'oracle:23-full')
        self.assertEqual(info_full['compose_db_image'], 'gvenzl/oracle-free:23-full')

    def test_dockersq_db_info_empty_tag_falls_back_to_default(self):
        """oracle: with empty tag behaves like unset (compose default)."""
        info = start.dockersq_db_info('oracle', '', 'oracle:')
        self.assertEqual(info['resolved_tag'], '23-slim')
        self.assertEqual(info['compose_db_image'], 'gvenzl/oracle-free:23-slim')

    def test_dbname_from_tag(self):
        """Test dbname_from_tag converts tag to dbname"""
        self.assertEqual(
            start.dbname_from_tag('2025.3.1-enterprise'),
            'dockersq_2025_3_1_enterprise'
        )
        self.assertEqual(
            start.dbname_from_tag('enterprise'),
            'dockersq_enterprise'
        )
        self.assertEqual(
            start.dbname_from_tag('10.8.0-developer'),
            'dockersq_10_8_0_developer'
        )

    def test_script_dir(self):
        """Test script_dir returns correct directory"""
        script_dir = start.script_dir()
        self.assertTrue(os.path.isdir(script_dir))
        self.assertTrue(script_dir.endswith('dockersq'))

    def test_resolve_file_path_exists(self):
        """Test resolve_file_path with existing file"""
        # Use this test file itself as an existing file
        test_file = __file__
        result = start.resolve_file_path(test_file, 'test_arg')
        self.assertTrue(os.path.isabs(result))
        self.assertTrue(os.path.exists(result))

    def test_resolve_file_path_not_exists(self):
        """Test resolve_file_path raises ValueError for non-existent file"""
        with self.assertRaises(ValueError) as context:
            start.resolve_file_path('/nonexistent/file.txt', '--test_arg')
        self.assertIn('--test_arg not found', str(context.exception))

    def test_resolve_file_path_expands_tilde(self):
        """Test resolve_file_path expands tilde"""
        # Create a temporary file in home directory for testing
        home_dir = os.path.expanduser('~')
        test_file = os.path.join(home_dir, '.bashrc')
        if os.path.exists(test_file):
            result = start.resolve_file_path('~/.bashrc', 'test')
            self.assertEqual(result, test_file)

    def test_set_nginx_vars_missing_key(self):
        """Test set_nginx_vars raises error when cert provided without key"""
        with self.assertRaises(ValueError) as context:
            start.set_nginx_vars('/build', {'cert': __file__, 'key': None})
        self.assertIn('--nginx_key is required', str(context.exception))

    def test_set_nginx_vars_missing_cert(self):
        """Test set_nginx_vars raises error when key provided without cert"""
        with self.assertRaises(ValueError) as context:
            start.set_nginx_vars('/build', {'cert': None, 'key': __file__})
        self.assertIn('--nginx_cert is required', str(context.exception))

    @patch.dict(os.environ, {}, clear=True)
    def test_set_nginx_vars_no_custom_certs(self):
        """Test set_nginx_vars sets env vars without custom certs"""
        build_context = '/test/build'
        start.set_nginx_vars(build_context, {})
        self.assertEqual(
            os.environ.get('DOCKERSQ_NGINX_CONF'),
            f"{build_context}/nginx.conf"
        )
        self.assertEqual(os.environ.get('DOCKERSQ_NGINX_CUSTOM_CERTS'), 'false')

    @patch.dict(os.environ, {}, clear=True)
    def test_set_nginx_vars_with_custom_certs(self):
        """Test set_nginx_vars sets env vars with custom certs"""
        build_context = '/test/build'
        cert_file = __file__
        key_file = __file__
        start.set_nginx_vars(
            build_context,
            {'cert': cert_file, 'key': key_file}
        )
        self.assertTrue(os.environ.get('DOCKERSQ_NGINX_CERT'))
        self.assertTrue(os.environ.get('DOCKERSQ_NGINX_KEY'))
        self.assertEqual(os.environ.get('DOCKERSQ_NGINX_CUSTOM_CERTS'), 'true')

    @patch.dict(os.environ, {}, clear=True)
    def test_set_keycloak_vars(self):
        """Test set_keycloak_vars sets environment variables"""
        data_dir = '/test/data'
        test_credential = 'test-only-value'  # noqa: not a real credential
        keycloak_opts = {
            'tag': '24.0.5',
            'admin': 'myadmin',
            'admin_password': test_credential,
            'port': '8888',
        }
        start.set_keycloak_vars(data_dir, keycloak_opts)
        self.assertEqual(os.environ.get('DOCKERSQ_KEYCLOAK_TAG'), '24.0.5')
        self.assertEqual(os.environ.get('DOCKERSQ_KEYCLOAK_ADMIN'), 'myadmin')
        self.assertEqual(os.environ.get('DOCKERSQ_KEYCLOAK_ADMIN_PASSWORD'), test_credential)
        self.assertEqual(os.environ.get('DOCKERSQ_KEYCLOAK_PORT'), '8888')
        self.assertEqual(
            os.environ.get('DOCKERSQ_KEYCLOAK_REALM_FILE'),
            f"{data_dir}/keycloak-realm.json"
        )

    @patch.dict(os.environ, {}, clear=True)
    def test_set_sq_build_vars(self):
        """Test set_sq_build_vars sets environment variables"""
        sq_build_opts = {
            'version': '2026.2.0.121052',
            'jfrog_token': 'test-token-123',
        }
        start.set_sq_build_vars(sq_build_opts)
        self.assertEqual(os.environ.get('DOCKERSQ_VERSION'), '2026.2.0.121052')
        self.assertEqual(os.environ.get('DOCKERSQ_JFROG_TOKEN'), 'test-token-123')

    @patch.dict(os.environ, {}, clear=True)
    def test_set_compose_file_vars_basic(self):
        """Test set_compose_file_vars sets basic environment variables"""
        start.set_compose_file_vars(
            tag='enterprise',
            db_server_service=None,
            dbname='dockersq_enterprise',
            build_context='/build',
            dbtag=None,
            env_file=None,
            ca_cert=None,
        )
        self.assertEqual(os.environ.get('DOCKERSQ_TAG'), 'enterprise')
        self.assertEqual(os.environ.get('DOCKERSQ_BUILDCONTEXT'), '/build')

    @patch.dict(os.environ, {}, clear=True)
    def test_set_compose_file_vars_with_db(self):
        """Test set_compose_file_vars with database"""
        start.set_compose_file_vars(
            tag='enterprise',
            db_server_service='postgresql',
            dbname='dockersq_enterprise',
            build_context='/build',
            dbtag='15',
            env_file=None,
            ca_cert=None,
        )
        self.assertEqual(os.environ.get('DOCKERSQ_TAG'), 'enterprise')
        self.assertEqual(os.environ.get('DOCKERSQ_DEPS'), 'postgresql')
        self.assertEqual(os.environ.get('DOCKERSQ_DBNAME'), 'dockersq_enterprise')
        self.assertEqual(os.environ.get('DOCKERSQ_DBTAG'), '15')

    @patch('requests.get')
    def test_fetch_latest_sq_version(self, mock_get):
        """Test _fetch_latest_sq_version fetches latest version from JFrog"""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            'children': [
                {'uri': '/2026.1.0.120000', 'folder': True},
                {'uri': '/2026.2.0.121052', 'folder': True},
                {'uri': '/2025.3.1.119000', 'folder': True},
            ]
        }
        mock_get.return_value = mock_response

        version = start._fetch_latest_sq_version('test-token')
        self.assertEqual(version, '2026.2.0.121052')
        mock_get.assert_called_once()

    @patch('requests.get')
    def test_fetch_latest_sq_version_no_versions(self, mock_get):
        """Test _fetch_latest_sq_version raises error when no versions found"""
        mock_response = MagicMock()
        mock_response.json.return_value = {'children': []}
        mock_get.return_value = mock_response

        with self.assertRaises(ValueError) as context:
            start._fetch_latest_sq_version('test-token')
        self.assertIn('No SonarQube Enterprise versions found', str(context.exception))


class TestDockerSqUtils(unittest.TestCase):
    """Test dockersq utility functions"""

    def test_dbname_from_container(self):
        """Test dbname_from_container converts container name to dbname"""
        self.assertEqual(
            dbname_from_container('dockersq_enterprise-postgres'),
            'dockersq_enterprise_postgres'
        )
        self.assertEqual(
            dbname_from_container('dockersq_2025-3-1-enterprise'),
            'dockersq_2025_3_1_enterprise'
        )

    @patch('sonar.utils.dockersq.docker.ps')
    def test_docker_installed_true(self, mock_ps):
        """Test docker_installed returns True when docker is available"""
        mock_ps.return_value = []
        self.assertTrue(docker_installed())

    @patch('sonar.utils.dockersq.docker.ps')
    def test_docker_installed_false(self, mock_ps):
        """Test docker_installed returns False when docker is not available"""
        from python_on_whales import ClientNotFoundError
        mock_ps.side_effect = ClientNotFoundError('docker not found')
        self.assertFalse(docker_installed())


class TestStartMainIntegration(unittest.TestCase):
    """Integration tests for start.main function"""

    @patch('sonar.scripts.dockersq.start.start_sq')
    @patch('sonar.scripts.dockersq.start.init_docker_client')
    def test_main_basic_h2(self, mock_init_client, mock_start_sq):
        """Test main function with basic H2 setup"""
        mock_client = MagicMock()
        mock_init_client.return_value = mock_client

        start.main(tag='enterprise', dbimage='h2')

        mock_init_client.assert_called_once()
        # Verify start_sq was called with correct arguments
        self.assertEqual(mock_start_sq.call_count, 1)
        args = mock_start_sq.call_args[0]
        self.assertEqual(args[0], mock_client)
        self.assertIsNone(args[1])  # db_server_service

    @patch('sonar.scripts.dockersq.start.start_sq')
    @patch('sonar.scripts.dockersq.start.init_docker_client')
    def test_main_with_postgres(self, mock_init_client, mock_start_sq):
        """Test main function with PostgreSQL"""
        mock_client = MagicMock()
        mock_init_client.return_value = mock_client

        start.main(tag='enterprise', dbimage='postgres')

        mock_init_client.assert_called_once()
        # Verify start_sq was called with PostgreSQL
        self.assertEqual(mock_start_sq.call_count, 1)
        args = mock_start_sq.call_args[0]
        self.assertEqual(args[0], mock_client)
        self.assertEqual(args[1], 'postgresql')

    @patch('sonar.scripts.dockersq.start.configure_saml')
    @patch('sonar.scripts.dockersq.start.start_sq')
    @patch('sonar.scripts.dockersq.start.init_docker_client')
    def test_main_with_keycloak(
        self, mock_init_client, mock_start_sq, mock_configure_saml
    ):
        """Test main function with Keycloak enabled"""
        mock_client = MagicMock()
        mock_init_client.return_value = mock_client

        keycloak_opts = {
            'enabled': True,
            'port': '8080',
            'realm': 'sonarqube',
        }

        start.main(
            tag='enterprise',
            dbimage='postgres',
            keycloak_opts=keycloak_opts
        )

        mock_start_sq.assert_called_once_with(
            mock_client, 'postgresql', {}, True, False
        )
        mock_configure_saml.assert_called_once_with(
            keycloak_port='8080',
            keycloak_realm='sonarqube'
        )

    @patch('sonar.scripts.dockersq.start._fetch_latest_sq_version')
    @patch('sonar.scripts.dockersq.start.start_sq')
    @patch('sonar.scripts.dockersq.start.init_docker_client')
    def test_main_with_sq_version_latest(
        self, mock_init_client, mock_start_sq, mock_fetch_latest
    ):
        """Test main function with --sq_version latest"""
        mock_client = MagicMock()
        mock_init_client.return_value = mock_client
        mock_fetch_latest.return_value = '2026.2.0.121052'

        sq_build_opts = {
            'version': 'latest',
            'jfrog_token': 'test-token',
        }

        start.main(
            tag='enterprise',
            dbimage='h2',
            sq_build_opts=sq_build_opts
        )

        mock_fetch_latest.assert_called_once_with('test-token')
        mock_client.compose.build.assert_called_once()

    @patch.dict(os.environ, {'JFROG_TOKEN': 'env-token'})
    @patch('sonar.scripts.dockersq.start.start_sq')
    @patch('sonar.scripts.dockersq.start.init_docker_client')
    def test_main_with_sq_version_from_env(
        self, mock_init_client, mock_start_sq
    ):
        """Test main function with JFrog token from environment"""
        mock_client = MagicMock()
        mock_init_client.return_value = mock_client

        sq_build_opts = {
            'version': '2026.2.0.121052',
            'jfrog_token': None,  # Should fall back to env
        }

        start.main(
            tag='enterprise',
            dbimage='h2',
            sq_build_opts=sq_build_opts
        )

        mock_client.compose.build.assert_called_once()

    def test_main_with_sq_version_no_token(self):
        """Test main function exits when sq_version provided without token"""
        sq_build_opts = {
            'version': '2026.2.0.121052',
            'jfrog_token': None,
        }

        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(SystemExit) as context:
                start.main(
                    tag='enterprise',
                    dbimage='h2',
                    sq_build_opts=sq_build_opts
                )
            # Verify the exit message contains the expected error
            self.assertIn('--sq_version requires a JFrog identity token', str(context.exception))


class TestSAMLConfiguration(unittest.TestCase):
    """Test SAML/Keycloak configuration functions"""

    @patch('requests.get')
    def test_fetch_keycloak_cert(self, mock_get):
        """Test _fetch_keycloak_cert extracts certificate from XML"""
        xml_response = '''<?xml version="1.0"?>
        <EntityDescriptor xmlns="urn:oasis:names:tc:SAML:2.0:metadata"
                          xmlns:ds="http://www.w3.org/2000/09/xmldsig#">
          <IDPSSODescriptor>
            <KeyDescriptor use="signing">
              <ds:KeyInfo>
                <ds:X509Data>
                  <ds:X509Certificate>TEST_CERT_DATA</ds:X509Certificate>
                </ds:X509Data>
              </ds:KeyInfo>
            </KeyDescriptor>
          </IDPSSODescriptor>
        </EntityDescriptor>
        '''
        mock_response = MagicMock()
        mock_response.content = xml_response.encode()
        mock_get.return_value = mock_response

        cert = start._fetch_keycloak_cert('8080', 'sonarqube')
        self.assertEqual(cert, 'TEST_CERT_DATA')

    @patch('time.sleep')
    @patch('requests.get')
    def test_wait_for_url_success(self, mock_get, mock_sleep):
        """Test _wait_for_url succeeds when URL returns 200"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_get.return_value = mock_response

        result = start._wait_for_url('http://localhost:8080', 'Test Service')
        self.assertTrue(result)

    @patch('time.sleep')
    @patch('time.time')
    @patch('requests.get')
    def test_wait_for_url_timeout(self, mock_get, mock_time, mock_sleep):
        """Test _wait_for_url raises TimeoutError when timeout expires"""
        mock_get.side_effect = Exception('Connection refused')
        # Mock time to simulate timeout - needs enough values for the loop
        mock_time.side_effect = [0, 5, 10, 15, 20, 25, 30, 121, 122, 123]

        with self.assertRaises(TimeoutError) as context:
            start._wait_for_url('http://localhost:8080', 'Test Service', timeout=120)
        self.assertIn('did not become ready', str(context.exception))


class TestLicenseActivation(unittest.TestCase):
    """Tests for enterprise license activation functions"""

    @patch('requests.get')
    def test_fetch_ee_license_returns_line_4(self, mock_get):
        """_fetch_ee_license should return the 4th line (index 3) of the license file"""
        mock_response = MagicMock()
        mock_response.text = 'line1\nline2\nline3\nACTUAL_LICENSE_KEY\n'
        mock_get.return_value = mock_response

        result = start._fetch_ee_license(github_token='test-token')

        self.assertEqual(result, 'ACTUAL_LICENSE_KEY')
        mock_get.assert_called_once()
        call_args = mock_get.call_args
        self.assertIn('Authorization', call_args[1].get('headers', call_args[0][1] if len(call_args[0]) > 1 else {}))

    @patch('requests.get')
    def test_fetch_ee_license_uses_github_token_env(self, mock_get):
        """_fetch_ee_license should fall back to GITHUB_TOKEN env var"""
        mock_response = MagicMock()
        mock_response.text = 'l1\nl2\nl3\nLICENSE_FROM_ENV\n'
        mock_get.return_value = mock_response

        with patch.dict(os.environ, {'GITHUB_TOKEN': 'env-gh-token'}):
            result = start._fetch_ee_license()

        self.assertEqual(result, 'LICENSE_FROM_ENV')
        headers = mock_get.call_args[1].get('headers', {})
        self.assertIn('token env-gh-token', headers.get('Authorization', ''))

    @patch('requests.get')
    def test_fetch_ee_license_no_auth_when_no_token(self, mock_get):
        """_fetch_ee_license should send no Authorization header when no token is available"""
        mock_response = MagicMock()
        mock_response.text = 'l1\nl2\nl3\nLICENSE\n'
        mock_get.return_value = mock_response

        with patch.dict(os.environ, {}, clear=True):
            start._fetch_ee_license()

        headers = mock_get.call_args[1].get('headers', {})
        self.assertEqual(headers, {})

    @patch('requests.post')
    def test_activate_sq_license_success(self, mock_post):
        """_activate_sq_license should POST to api/editions/set_license with form data"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_post.return_value = mock_response

        start._activate_sq_license('MY_LICENSE_KEY')

        mock_post.assert_called_once()
        call_args, call_kwargs = mock_post.call_args
        self.assertIn('api/editions/set_license', call_args[0])
        self.assertEqual(call_kwargs.get('data'), {'license': 'MY_LICENSE_KEY'})
        self.assertNotIn('json', call_kwargs)

    @patch('requests.post')
    def test_activate_sq_license_non_200_raises(self, mock_post):
        """_activate_sq_license raises HTTPError on non-200 response"""
        mock_response = MagicMock()
        mock_response.status_code = 400
        mock_response.text = 'Bad Request'
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError('400')
        mock_post.return_value = mock_response

        with self.assertRaises(requests.exceptions.HTTPError):
            start._activate_sq_license('BAD_KEY')

    @patch('sonar.scripts.dockersq.start.activate_enterprise_license')
    @patch('sonar.scripts.dockersq.start.start_sq')
    @patch('sonar.scripts.dockersq.start.init_docker_client')
    def test_main_calls_activate_enterprise_license_when_set_license(
        self, mock_init_client, mock_start_sq, mock_activate
    ):
        """main() should call activate_enterprise_license after start_sq when set_license=True"""
        mock_client = MagicMock()
        mock_init_client.return_value = mock_client

        start.main(tag='enterprise', dbimage='h2', set_license=True)

        mock_start_sq.assert_called_once()
        mock_activate.assert_called_once()

    @patch('sonar.scripts.dockersq.start.activate_enterprise_license')
    @patch('sonar.scripts.dockersq.start.start_sq')
    @patch('sonar.scripts.dockersq.start.init_docker_client')
    def test_main_does_not_activate_license_by_default(
        self, mock_init_client, mock_start_sq, mock_activate
    ):
        """main() should NOT call activate_enterprise_license when set_license is not passed"""
        mock_client = MagicMock()
        mock_init_client.return_value = mock_client

        start.main(tag='enterprise', dbimage='h2')

        mock_start_sq.assert_called_once()
        mock_activate.assert_not_called()

    @patch.dict(os.environ, {'GITHUB_TOKEN': 'my-token'})
    def test_prompt_github_token_returns_env_token(self):
        """_prompt_github_token should return GITHUB_TOKEN from env without prompting"""
        result = start._prompt_github_token()
        self.assertEqual(result, 'my-token')

    @patch('sonar.scripts.dockersq.start.getpass', return_value='typed-token')
    def test_prompt_github_token_prompts_when_no_env(self, mock_getpass):
        """_prompt_github_token should prompt the user when GITHUB_TOKEN is not set"""
        with patch.dict(os.environ, {}, clear=True):
            result = start._prompt_github_token()
        self.assertEqual(result, 'typed-token')
        mock_getpass.assert_called_once()

    @patch('sonar.scripts.dockersq.start.getpass', return_value='')
    def test_prompt_github_token_exits_on_empty_input(self, mock_getpass):
        """_prompt_github_token should exit when user enters an empty token"""
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(SystemExit):
                start._prompt_github_token()


class TestBuildComposeFiles(unittest.TestCase):
    """Tests for _build_compose_files compose file list construction"""

    DATA = '/data'

    def _build(self, db_server_service=None, ca_cert=None, nginx_opts=None,
               keycloak_opts=None, sq_build_opts=None):
        return start._build_compose_files(
            self.DATA,
            db_server_service,
            ca_cert,
            nginx_opts or {},
            keycloak_opts or {},
            sq_build_opts,
        )

    def test_h2_only(self):
        files = self._build()
        self.assertEqual(files, [f'{self.DATA}/h2.yml'])

    def test_postgresql(self):
        files = self._build(db_server_service='postgresql')
        self.assertIn(f'{self.DATA}/h2.yml', files)
        self.assertIn(f'{self.DATA}/postgresql.yml', files)
        self.assertEqual(files.index(f'{self.DATA}/h2.yml'), 0)

    def test_oracle(self):
        files = self._build(db_server_service='oracle')
        self.assertIn(f'{self.DATA}/oracle.yml', files)
        self.assertNotIn(f'{self.DATA}/sqlserver-ca-cert.yml', files)

    def test_sqlserver(self):
        files = self._build(db_server_service='sqlserver')
        self.assertIn(f'{self.DATA}/sqlserver.yml', files)

    def test_sqlserver_with_ca_cert(self):
        files = self._build(db_server_service='sqlserver', ca_cert='/path/to/cert.crt')
        self.assertIn(f'{self.DATA}/sqlserver.yml', files)
        self.assertIn(f'{self.DATA}/sqlserver-ca-cert.yml', files)

    def test_ca_cert_not_added_for_non_sqlserver(self):
        files = self._build(db_server_service='postgresql', ca_cert='/path/to/cert.crt')
        self.assertNotIn(f'{self.DATA}/sqlserver-ca-cert.yml', files)

    def test_nginx(self):
        files = self._build(nginx_opts={'enabled': True})
        self.assertIn(f'{self.DATA}/nginx.yml', files)
        self.assertNotIn(f'{self.DATA}/nginx-custom-certs.yml', files)

    def test_nginx_with_custom_certs(self):
        files = self._build(nginx_opts={'enabled': True, 'cert': '/c.crt', 'key': '/k.key'})
        self.assertIn(f'{self.DATA}/nginx.yml', files)
        self.assertIn(f'{self.DATA}/nginx-custom-certs.yml', files)

    def test_nginx_disabled_excludes_nginx_files(self):
        files = self._build(nginx_opts={'enabled': False})
        self.assertNotIn(f'{self.DATA}/nginx.yml', files)

    def test_keycloak(self):
        files = self._build(keycloak_opts={'enabled': True})
        self.assertIn(f'{self.DATA}/keycloak.yml', files)

    def test_keycloak_disabled(self):
        files = self._build(keycloak_opts={'enabled': False})
        self.assertNotIn(f'{self.DATA}/keycloak.yml', files)

    @patch('sonar.scripts.dockersq.start.set_sq_build_vars')
    def test_sq_build(self, mock_set_vars):
        files = self._build(sq_build_opts={'version': '2026.2.0.121052', 'jfrog_token': 't'})
        self.assertIn(f'{self.DATA}/sq-build.yml', files)
        mock_set_vars.assert_called_once()

    def test_sq_build_not_added_without_version(self):
        files = self._build(sq_build_opts={'version': None})
        self.assertNotIn(f'{self.DATA}/sq-build.yml', files)

    def test_all_options_ordering(self):
        """h2.yml must always be first; db overlay before nginx before keycloak"""
        files = self._build(
            db_server_service='postgresql',
            nginx_opts={'enabled': True},
            keycloak_opts={'enabled': True},
        )
        self.assertEqual(files[0], f'{self.DATA}/h2.yml')
        pg_idx = files.index(f'{self.DATA}/postgresql.yml')
        ng_idx = files.index(f'{self.DATA}/nginx.yml')
        kc_idx = files.index(f'{self.DATA}/keycloak.yml')
        self.assertLess(pg_idx, ng_idx)
        self.assertLess(ng_idx, kc_idx)


class TestStartSq(unittest.TestCase):
    """Tests for start_sq service list and compose.up invocation"""

    def _run(self, db_server_service=None, nginx_opts=None, keycloak=False, no_pull=False):
        mock_docker = MagicMock()
        start.start_sq(mock_docker, db_server_service, nginx_opts or {}, keycloak, no_pull)
        return mock_docker.compose.up.call_args

    def test_h2_services(self):
        call_args = self._run()
        services = call_args[1]['services']
        self.assertEqual(services, ['sq'])

    def test_db_services_include_db(self):
        call_args = self._run(db_server_service='postgresql')
        services = call_args[1]['services']
        self.assertIn('sq', services)
        self.assertIn('db', services)

    def test_nginx_appended(self):
        call_args = self._run(db_server_service='postgresql', nginx_opts={'enabled': True})
        self.assertIn('nginx', call_args[1]['services'])

    def test_nginx_not_appended_when_disabled(self):
        call_args = self._run(nginx_opts={'enabled': False})
        self.assertNotIn('nginx', call_args[1]['services'])

    def test_keycloak_appended(self):
        call_args = self._run(keycloak=True)
        self.assertIn('keycloak', call_args[1]['services'])

    def test_no_pull_flag(self):
        call_args = self._run(no_pull=True)
        self.assertEqual(call_args[1]['pull'], 'never')

    def test_pull_missing_by_default(self):
        call_args = self._run(no_pull=False)
        self.assertEqual(call_args[1]['pull'], 'missing')


class TestNukeYesFlag(unittest.TestCase):
    """Tests for nuke() --yes flag"""

    @patch('sonar.utils.dockersq.docker.network.prune')
    @patch('sonar.utils.dockersq.prune_volumes')
    @patch('sonar.utils.dockersq.prune_containers')
    @patch('sonar.utils.dockersq.stop_all')
    @patch('sonar.utils.dockersq.ls_all_objects')
    def test_nuke_yes_skips_prompt(
        self, mock_ls, mock_stop, mock_prune_c, mock_prune_v, mock_net_prune
    ):
        nuke(yes=True)
        mock_stop.assert_called_once()
        mock_prune_c.assert_called_once()
        mock_prune_v.assert_called_once()

    @patch('builtins.input', return_value='n')
    @patch('sonar.utils.dockersq.stop_all')
    @patch('sonar.utils.dockersq.ls_all_objects')
    def test_nuke_no_flag_prompts_and_aborts_on_n(self, mock_ls, mock_stop, mock_input):
        nuke(yes=False)
        mock_input.assert_called_once()
        mock_stop.assert_not_called()

    @patch('sonar.utils.dockersq.docker.network.prune')
    @patch('sonar.utils.dockersq.prune_volumes')
    @patch('sonar.utils.dockersq.prune_containers')
    @patch('builtins.input', return_value='Y')
    @patch('sonar.utils.dockersq.stop_all')
    @patch('sonar.utils.dockersq.ls_all_objects')
    def test_nuke_no_flag_proceeds_on_Y(
        self, mock_ls, mock_stop, mock_input, mock_prune_c, mock_prune_v, mock_net_prune
    ):
        nuke(yes=False)
        mock_stop.assert_called_once()


class TestParserTagDbSwap(unittest.TestCase):
    """Tests for positional arg disambiguation in dockersq_start_func"""

    def _make_args(self, tag='enterprise', db_image='h2', **kwargs):
        defaults = {
            'tag': tag, 'db_image': db_image, 'env_file': None, 'nginx': False,
            'nginx_cert': None, 'nginx_key': None, 'nginx_conf': None,
            'keycloak': False, 'keycloak_tag': None, 'keycloak_admin': None,
            'keycloak_admin_password': None, 'keycloak_port': None,
            'keycloak_realm_file': None, 'no_pull': False, 'ca_cert': None,
            'verbose': 0, 'sq_version': None, 'jfrog_token': None, 'set_license': False,
        }
        defaults.update(kwargs)
        return Namespace(**defaults)

    @patch('sonar.scripts.dockersq.start.main')
    @patch('sonar.cli.nemo.parsers.nemo_dockersq.docker_installed', return_value=True)
    def test_oracle_as_first_positional_swapped(self, _, mock_main):
        """nemo dockersq start oracle → tag=enterprise, dbimage=oracle"""
        dockersq_start_func(self._make_args(tag='oracle', db_image='h2'))
        mock_main.assert_called_once()
        self.assertEqual(mock_main.call_args[1]['tag'], 'enterprise')
        self.assertEqual(mock_main.call_args[1]['dbimage'], 'oracle')

    @patch('sonar.scripts.dockersq.start.main')
    @patch('sonar.cli.nemo.parsers.nemo_dockersq.docker_installed', return_value=True)
    def test_pg_as_first_positional_swapped(self, _, mock_main):
        """nemo dockersq start pg → tag=enterprise, dbimage=pg"""
        dockersq_start_func(self._make_args(tag='pg', db_image='h2'))
        self.assertEqual(mock_main.call_args[1]['tag'], 'enterprise')
        self.assertEqual(mock_main.call_args[1]['dbimage'], 'pg')

    @patch('sonar.scripts.dockersq.start.main')
    @patch('sonar.cli.nemo.parsers.nemo_dockersq.docker_installed', return_value=True)
    def test_explicit_tag_and_db_not_swapped(self, _, mock_main):
        """nemo dockersq start 25.1 oracle → tag=25.1, dbimage=oracle (no swap)"""
        dockersq_start_func(self._make_args(tag='25.1', db_image='oracle'))
        self.assertEqual(mock_main.call_args[1]['tag'], '25.1')
        self.assertEqual(mock_main.call_args[1]['dbimage'], 'oracle')

    @patch('sonar.scripts.dockersq.start.main')
    @patch('sonar.cli.nemo.parsers.nemo_dockersq.docker_installed', return_value=True)
    def test_oracle_with_tag_not_swapped(self, _, mock_main):
        """nemo dockersq start oracle:23-full → swapped correctly"""
        dockersq_start_func(self._make_args(tag='oracle:23-full', db_image='h2'))
        self.assertEqual(mock_main.call_args[1]['tag'], 'enterprise')
        self.assertEqual(mock_main.call_args[1]['dbimage'], 'oracle:23-full')

    @patch('sonar.scripts.dockersq.start.main')
    @patch('sonar.cli.nemo.parsers.nemo_dockersq.docker_installed', return_value=True)
    def test_h2_not_swapped(self, _, mock_main):
        """nemo dockersq start → tag=enterprise, dbimage=h2 unchanged"""
        dockersq_start_func(self._make_args(tag='enterprise', db_image='h2'))
        self.assertEqual(mock_main.call_args[1]['tag'], 'enterprise')
        self.assertEqual(mock_main.call_args[1]['dbimage'], 'h2')


class TestSqAuth(unittest.TestCase):
    """Tests for _sq_auth helper"""

    @patch.dict(os.environ, {}, clear=True)
    def test_default_auth(self):
        auth = start._sq_auth()
        self.assertEqual(auth.username, 'admin')
        self.assertEqual(auth.password, 'admin')

    @patch.dict(os.environ, {'SONAR_TOKEN': 'myuser:mypass'})
    def test_auth_from_env(self):
        auth = start._sq_auth()
        self.assertEqual(auth.username, 'myuser')
        self.assertEqual(auth.password, 'mypass')

    @patch.dict(os.environ, {'SONAR_TOKEN': 'token-only'})
    def test_auth_token_only(self):
        auth = start._sq_auth()
        self.assertEqual(auth.username, 'token-only')
        self.assertEqual(auth.password, '')


class TestWaitForSqReady(unittest.TestCase):
    """Tests for _wait_for_sq_ready (used by configure_saml and activate_enterprise_license)"""

    @patch('time.sleep')
    @patch('requests.get')
    def test_returns_true_when_status_up(self, mock_get, mock_sleep):
        mock_response = MagicMock()
        mock_response.json.return_value = {'status': 'UP'}
        mock_get.return_value = mock_response
        self.assertTrue(start._wait_for_sq_ready('http://localhost:9000/api/system/status'))

    @patch('time.sleep')
    @patch('time.time')
    @patch('requests.get')
    def test_raises_timeout_when_never_up(self, mock_get, mock_time, mock_sleep):
        mock_response = MagicMock()
        mock_response.json.return_value = {'status': 'STARTING'}
        mock_get.return_value = mock_response
        mock_time.side_effect = [0, 10, 20, 30, 61, 62]
        with self.assertRaises(TimeoutError):
            start._wait_for_sq_ready('http://localhost:9000/api/system/status', timeout=60)

    @patch('time.sleep')
    @patch('requests.get')
    def test_retries_on_connection_error(self, mock_get, mock_sleep):
        up_response = MagicMock()
        up_response.json.return_value = {'status': 'UP'}
        mock_get.side_effect = [Exception('refused'), up_response]
        result = start._wait_for_sq_ready('http://localhost:9000/api/system/status')
        self.assertTrue(result)
        self.assertEqual(mock_get.call_count, 2)


class TestConfigureSonarQubeSaml(unittest.TestCase):
    """Tests for _configure_sonarqube_saml and _create_sonarqube_group"""

    @patch('requests.post')
    def test_configure_sonarqube_saml_posts_all_settings(self, mock_post):
        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response

        start._configure_sonarqube_saml(
            sq_url='http://localhost:9000',
            keycloak_port='8080',
            realm='sonarqube',
            cert='CERT_DATA',
        )

        posted_keys = {c[1]['data']['key'] for c in mock_post.call_args_list}
        self.assertIn('sonar.auth.saml.enabled', posted_keys)
        self.assertIn('sonar.auth.saml.certificate.secured', posted_keys)
        self.assertIn('sonar.auth.saml.loginUrl', posted_keys)

    @patch('requests.post')
    def test_configure_sonarqube_saml_uses_cert(self, mock_post):
        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response

        start._configure_sonarqube_saml('http://localhost:9000', '8080', 'myrealm', 'MY_CERT')

        cert_calls = [
            c for c in mock_post.call_args_list
            if c[1]['data'].get('key') == 'sonar.auth.saml.certificate.secured'
        ]
        self.assertEqual(len(cert_calls), 1)
        self.assertEqual(cert_calls[0][1]['data']['value'], 'MY_CERT')

    @patch('requests.post')
    def test_create_sonarqube_group_success(self, mock_post):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_post.return_value = mock_response

        start._create_sonarqube_group('http://localhost:9000', 'mygroup')

        mock_post.assert_called_once()
        self.assertEqual(mock_post.call_args[1]['data'], {'name': 'mygroup'})

    @patch('requests.post')
    def test_create_sonarqube_group_already_exists(self, mock_post):
        mock_response = MagicMock()
        mock_response.status_code = 400
        mock_post.return_value = mock_response

        try:
            start._create_sonarqube_group('http://localhost:9000', 'existinggroup')
        except Exception:
            self.fail('_create_sonarqube_group should not raise when group already exists (400)')


class TestActivateEnterpriseLicenseIntegration(unittest.TestCase):
    """Integration tests for the full activate_enterprise_license flow"""

    @patch('sonar.scripts.dockersq.start._activate_sq_license')
    @patch('sonar.scripts.dockersq.start._wait_for_sq_ready')
    @patch('sonar.scripts.dockersq.start._fetch_ee_license')
    def test_activate_enterprise_license_full_flow(
        self, mock_fetch, mock_wait, mock_activate
    ):
        mock_fetch.return_value = 'MY_KEY'

        start.activate_enterprise_license(github_token='gh-token')

        mock_fetch.assert_called_once_with('gh-token')
        mock_wait.assert_called_once_with('http://localhost:9000/api/system/status')
        mock_activate.assert_called_once_with('MY_KEY', 'http://localhost:9000')

    @patch('sonar.scripts.dockersq.start._activate_sq_license')
    @patch('sonar.scripts.dockersq.start._wait_for_sq_ready')
    @patch('sonar.scripts.dockersq.start._fetch_ee_license')
    @patch('sonar.scripts.dockersq.start._prompt_github_token', return_value='prompted-token')
    def test_activate_enterprise_license_prompts_when_no_token(
        self, mock_prompt, mock_fetch, mock_wait, mock_activate
    ):
        mock_fetch.return_value = 'KEY'
        start.activate_enterprise_license()
        mock_prompt.assert_called_once()
        mock_fetch.assert_called_once_with('prompted-token')
        mock_wait.assert_called_once_with('http://localhost:9000/api/system/status')


class TestVendorDataSync(unittest.TestCase):
    """Validate that DSQ_VENDOR_DATA in config-generator.html matches dockersq_vendors.json.

    This is the structural link that makes a missed vendor update detectable in CI.
    """

    _JS_CONST_RE = re.compile(
        r'const\s+DSQ_VENDOR_DATA\s*=\s*\[(.*?)\];',
        re.DOTALL,
    )
    _ENTRY_RE = re.compile(
        r"\{\s*service\s*:\s*'([^']+)'\s*,"
        r"\s*html_key\s*:\s*'([^']+)'\s*,"
        r"\s*display_name\s*:\s*'([^']+)'\s*,"
        r"\s*default_tag\s*:\s*'([^']+)'\s*,"
        r"\s*compose_image_template\s*:\s*'([^']+)'\s*\}",
    )

    @classmethod
    def _load_json(cls) -> list:
        path = os.path.normpath(
            os.path.join(os.path.dirname(__file__), '..', 'src', 'sonar', 'data', 'dockersq_vendors.json')
        )
        with open(path) as f:
            return json.load(f)

    @classmethod
    def _load_html_vendors(cls) -> list:
        path = os.path.normpath(
            os.path.join(os.path.dirname(__file__), '..', 'docs', 'config-generator.html')
        )
        with open(path) as f:
            html = f.read()
        m = cls._JS_CONST_RE.search(html)
        if not m:
            raise AssertionError("DSQ_VENDOR_DATA constant not found in config-generator.html")
        entries = cls._ENTRY_RE.findall(m.group(1))
        return [
            {
                'service': e[0],
                'html_key': e[1],
                'display_name': e[2],
                'default_tag': e[3],
                'compose_image_template': e[4],
            }
            for e in entries
        ]

    def test_html_vendor_count_matches_json(self):
        """HTML DSQ_VENDOR_DATA must have the same number of entries as the JSON file."""
        self.assertEqual(len(self._load_html_vendors()), len(self._load_json()))

    def test_html_vendor_data_matches_json(self):
        """Every field in DSQ_VENDOR_DATA must exactly match dockersq_vendors.json."""
        json_by_service = {v['service']: v for v in self._load_json()}
        html_by_service = {v['service']: v for v in self._load_html_vendors()}
        self.assertEqual(
            set(json_by_service.keys()), set(html_by_service.keys()),
            "Vendor service keys differ between JSON and HTML",
        )
        for service, json_entry in json_by_service.items():
            html_entry = html_by_service[service]
            for field in ('html_key', 'display_name', 'default_tag', 'compose_image_template'):
                self.assertEqual(
                    json_entry[field], html_entry[field],
                    f"Field '{field}' for vendor '{service}' differs: "
                    f"JSON={json_entry[field]!r}, HTML={html_entry[field]!r}",
                )

    def test_python_vendor_data_matches_json(self):
        """_VENDOR_DATA loaded by start.py must match dockersq_vendors.json."""
        json_vendors = self._load_json()
        self.assertEqual(len(start._VENDOR_DATA), len(json_vendors))
        json_by_service = {v['service']: v for v in json_vendors}
        for vendor in start._VENDOR_DATA:
            service = vendor['service']
            self.assertIn(service, json_by_service)
            for field in ('html_key', 'display_name', 'default_tag', 'compose_image_template'):
                self.assertEqual(
                    vendor[field], json_by_service[service][field],
                    f"start.py _VENDOR_DATA field '{field}' for '{service}' differs from JSON",
                )


if __name__ == '__main__':
    unittest.main()
