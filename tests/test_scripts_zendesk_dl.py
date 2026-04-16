import unittest
import sonar.scripts.zendesk.dl
import tests.utils as utils
import os


class TestZendeskDl(unittest.TestCase):

    def setUp(self):
        super().setUp()

    def test_main_no_args(self):
        self.assertIsNone(sonar.scripts.zendesk.dl.main([]))

    def test_download_args(self):
        ticket_id = '1234'
        attachment = utils.load_data('zendesk_attachment.json')
        dl_args = sonar.scripts.zendesk.dl.download_args(
            attachment['content_url'],
            attachment['file_name']
        )
        self.assertEqual(dl_args['content_url'], attachment['content_url'])
        self.assertEqual(dl_args['file_name'], attachment['file_name'])
        self.assertEqual(dl_args['file_path'], './' + attachment['file_name'])
        self.assertEqual(dl_args['dl_dir'], './')
        self.assertTrue(dl_args['is_sif'])

        dl_args = sonar.scripts.zendesk.dl.download_args(
            attachment['content_url'],
            attachment['file_name'],
            '~/Downloads/tickets',
            ticket_id
        )
        expected_filename = attachment['file_name']
        expected_dl_path = os.path.expanduser(f'~/Downloads/tickets/{ticket_id}')
        expected_file_path =  f"{expected_dl_path}/{expected_filename}" 
        self.assertEqual(dl_args['content_url'], attachment['content_url'])
        self.assertEqual(dl_args['file_name'], expected_filename)
        self.assertEqual(dl_args['file_path'], expected_file_path)
        self.assertEqual(dl_args['dl_dir'], expected_dl_path)
        self.assertTrue(dl_args['is_sif'])
        