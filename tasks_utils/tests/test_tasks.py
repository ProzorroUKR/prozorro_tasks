from environment_settings import (
    API_HOST, API_TOKEN, API_VERSION, PUBLIC_API_HOST, DS_HOST, DS_USER, DS_PASSWORD, CONNECT_TIMEOUT,
    READ_TIMEOUT, DEFAULT_RETRY_AFTER,
)
from tasks_utils.tasks import attach_doc_to_tender, attach_evidence, upload_to_doc_service
from celery.exceptions import Retry
from unittest.mock import patch, MagicMock
import requests
import unittest


class AttachToTenderTestCase(unittest.TestCase):

    @patch("tasks_utils.tasks.get_task_result")
    @patch("tasks_utils.tasks.attach_doc_to_tender.retry")
    def test_exception_head(self, retry_mock, get_task_result_mock):
        get_task_result_mock.return_value = None
        retry_mock.side_effect = Retry

        tender_id = "a" * 32
        item_name = "award"
        item_id = "f" * 32
        data = {
            "url": "https://public-docs-sandbox.prozorro.gov.ua/get/3b29ac3b11164f3891e9439cab29053e?KeyID=9d92c6f9&Signature=dbLdN7Jw%252Bj%2F8OYGw57MtydmBpdhsjSMH1KKJwhvg8VWKSRb%252By%2Fmi5mImwBViHcGAwFe5wHu09vbGPIuCQQTIAw%253D%253D",
            "title": "26591010101017J1603101100000000111220172659.KVT",
            "hash": "md5:73ab99ea2d04a128ac0220ac7bb517b7",
            "format": "text/plain"
        }

        with patch("tasks_utils.tasks.requests") as requests_mock:
            requests_mock.head.side_effect = requests.exceptions.ConnectionError

            with self.assertRaises(Retry):
                attach_doc_to_tender(
                    data=data, tender_id=tender_id, item_name=item_name, item_id=item_id
                )

        url = "{host}/api/{version}/tenders/{tender_id}/awards/{award_id}/documents".format(
            host=API_HOST,
            version=API_VERSION,
            award_id=item_id,
            tender_id=tender_id,
        )

        requests_mock.head.assert_called_once_with(
            url,
            timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            headers={
                'Authorization': 'Bearer {}'.format(API_TOKEN),
                'User-agent': 'prozorro_tasks',
            }
        )
        requests_mock.post.assert_not_called()

    @patch("tasks_utils.tasks.get_task_result")
    @patch("tasks_utils.tasks.attach_doc_to_tender.retry")
    def test_exception_post(self, retry_mock, get_task_result_mock):
        retry_mock.side_effect = Retry
        get_task_result_mock.return_value = None
        tender_id = "a" * 32
        item_name = "award"
        item_id = "f" * 32
        data = {
            "url": "https://public-docs-sandbox.prozorro.gov.ua/get/3b29ac3b11164f3891e9439cab29053e?KeyID=9d92c6f9&Signature=dbLdN7Jw%252Bj%2F8OYGw57MtydmBpdhsjSMH1KKJwhvg8VWKSRb%252By%2Fmi5mImwBViHcGAwFe5wHu09vbGPIuCQQTIAw%253D%253D",
            "title": "26591010101017J1603101100000000111220172659.KVT",
            "hash": "md5:73ab99ea2d04a128ac0220ac7bb517b7",
            "format": "text/plain"
        }

        with patch("tasks_utils.tasks.requests") as requests_mock:
            requests_mock.head.return_value = MagicMock(
                status_code=200, cookies={"SERVER_ID": "YOUR_MOMS_LAPTOP"}
            )
            requests_mock.post.side_effect = requests.exceptions.ConnectionError

            with self.assertRaises(Retry):
                attach_doc_to_tender(data=data, tender_id=tender_id, item_name=item_name, item_id=item_id)

        url = "{host}/api/{version}/tenders/{tender_id}/awards/{award_id}/documents".format(
            host=API_HOST,
            version=API_VERSION,
            award_id=item_id,
            tender_id=tender_id,
        )

        requests_mock.head.assert_called_once_with(
            url,
            timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            headers={
                'Authorization': 'Bearer {}'.format(API_TOKEN),
                'User-agent': 'prozorro_tasks',
            }
        )
        requests_mock.post.assert_called_once_with(
            url,
            json={'data': data},
            cookies={"SERVER_ID": "YOUR_MOMS_LAPTOP"},
            timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            headers={
                'Authorization': 'Bearer {}'.format(API_TOKEN),
                'User-agent': 'prozorro_tasks',
            }
        )

    @patch("tasks_utils.tasks.get_task_result")
    def test_error_post(self, get_task_result_mock):
        get_task_result_mock.return_value = None
        tender_id = "a" * 32
        item_name = "award"
        item_id = "f" * 32
        data = {
            "url": "https://public-docs-sandbox.prozorro.gov.ua/get/3b29ac3b11164f3891e9439cab29053e?KeyID=9d92c6f9&Signature=dbLdN7Jw%252Bj%2F8OYGw57MtydmBpdhsjSMH1KKJwhvg8VWKSRb%252By%2Fmi5mImwBViHcGAwFe5wHu09vbGPIuCQQTIAw%253D%253D",
            "title": "26591010101017J1603101100000000111220172659.KVT",
            "hash": "md5:73ab99ea2d04a128ac0220ac7bb517b7",
            "format": "text/plain"
        }

        with patch("tasks_utils.tasks.requests") as requests_mock:
            requests_mock.head.return_value = MagicMock(
                status_code=200, cookies={"SERVER_ID": "YOUR_MOMS_LAPTOP"}
            )
            requests_mock.post.return_value = MagicMock(status_code=500, text="Unexpected smt")

            with self.assertRaises(Retry):
                attach_doc_to_tender(data=data, tender_id=tender_id, item_name=item_name, item_id=item_id)

        url = "{host}/api/{version}/tenders/{tender_id}/awards/{award_id}/documents".format(
            host=API_HOST,
            version=API_VERSION,
            award_id=item_id,
            tender_id=tender_id,
        )

        requests_mock.head.assert_called_once_with(
            url,
            timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            headers={
                'Authorization': 'Bearer {}'.format(API_TOKEN),
                'User-agent': 'prozorro_tasks',
            }
        )
        requests_mock.post.assert_called_once_with(
            url,
            json={'data': data},
            cookies={"SERVER_ID": "YOUR_MOMS_LAPTOP"},
            timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            headers={
                'Authorization': 'Bearer {}'.format(API_TOKEN),
                'User-agent': 'prozorro_tasks',
            }
        )

    @patch("tasks_utils.tasks.attach_evidence")
    @patch("tasks_utils.tasks.save_task_result")
    @patch("tasks_utils.tasks.get_task_result")
    def test_success(self, get_task_result_mock, save_task_result_mock, attach_evidence_mock):
        get_task_result_mock.return_value = None
        tender_id = "a" * 32
        item_name = "award"
        item_id = "f" * 32
        data = {
            "url": "https://public-docs-sandbox.prozorro.gov.ua/get/3b29ac3b11164f3891e9439cab29053e?KeyID=9d92c6f9&Signature=dbLdN7Jw%252Bj%2F8OYGw57MtydmBpdhsjSMH1KKJwhvg8VWKSRb%252By%2Fmi5mImwBViHcGAwFe5wHu09vbGPIuCQQTIAw%253D%253D",
            "title": "26591010101017J1603101100000000111220172659.KVT",
            "hash": "md5:73ab99ea2d04a128ac0220ac7bb517b7",
            "format": "text/plain",
            "documentType": "registerUSR",
        }

        with patch("tasks_utils.tasks.requests") as requests_mock:
            requests_mock.head.return_value = MagicMock(
                status_code=200, cookies={"SERVER_ID": "YOUR_MOMS_LAPTOP"}
            )
            requests_mock.post.return_value = MagicMock(
                status_code=201,
                json=lambda: {"data": {"id": "document_id"}},
            )

            attach_doc_to_tender(data=data, tender_id=tender_id, item_name=item_name, item_id=item_id)

        url = "{host}/api/{version}/tenders/{tender_id}/awards/{award_id}/documents".format(
            host=API_HOST,
            version=API_VERSION,
            award_id=item_id,
            tender_id=tender_id,
        )
        requests_mock.head.assert_called_once_with(
            url,
            timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            headers={
                'Authorization': 'Bearer {}'.format(API_TOKEN),
                'User-agent': 'prozorro_tasks',
            }
        )
        requests_mock.post.assert_called_once_with(
            url,
            json={'data': data},
            cookies={"SERVER_ID": "YOUR_MOMS_LAPTOP"},
            timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            headers={
                'Authorization': 'Bearer {}'.format(API_TOKEN),
                'User-agent': 'prozorro_tasks',
            }
        )
        get_task_result_mock.assert_called_once_with(
            attach_doc_to_tender,
            (data, tender_id, item_name, item_id)
        )
        save_task_result_mock.assert_called_once_with(
            attach_doc_to_tender,
            True,
            (data, tender_id, item_name, item_id)
        )
        attach_evidence_mock.delay.assert_called_once_with(
            tender_id=tender_id,
            award_id=item_id,
            document_id="document_id",
        )

    @patch("tasks_utils.tasks.save_task_result")
    @patch("tasks_utils.tasks.requests")
    @patch("tasks_utils.tasks.get_task_result")
    def test_saved_result(self, get_task_result_mock, requests_mock, save_task_result_mock):
        get_task_result_mock.return_value = True
        tender_id = "a" * 32
        item_name = "award"
        item_id = "f" * 32
        data = {
            "url": "https://public-docs-..",
            "title": "26591010101017J1603101100000000111220172659.KVT",
            "hash": "md5:73ab99ea2d04a128ac0220ac7bb517b7",
            "format": "text/plain"
        }

        attach_doc_to_tender(data=data, tender_id=tender_id, item_name=item_name, item_id=item_id)

        requests_mock.head.assert_not_called()
        requests_mock.post.assert_not_called()
        save_task_result_mock.assert_not_called()

    @patch("tasks_utils.tasks.get_task_result")
    def test_exception_post_422(self, get_task_result_mock):
        get_task_result_mock.return_value = None
        tender_id = "a" * 32
        item_name = "award"
        item_id = "f" * 32
        data = {
            "url": "https://public-docs-sandbox.prozorro.gov.ua/get/3b29ac3b11164f3891e9439cab29053e?KeyID=9d92c6f9&Signature=dbLdN7Jw%252Bj%2F8OYGw57MtydmBpdhsjSMH1KKJwhvg8VWKSRb%252By%2Fmi5mImwBViHcGAwFe5wHu09vbGPIuCQQTIAw%253D%253D",
            "title": "26591010101017J1603101100000000111220172659.KVT",
            "hash": "md5:73ab99ea2d04a128ac0220ac7bb517b7",
            "format": "text/plain"
        }

        with patch("tasks_utils.tasks.requests") as requests_mock:
            requests_mock.head.return_value = MagicMock(
                status_code=200, cookies={"SERVER_ID": "YOUR_MOMS_LAPTOP"}
            )
            requests_mock.post.return_value = MagicMock(status_code=422, text="Unexpected smt")

            attach_doc_to_tender(data=data, tender_id=tender_id, item_name=item_name, item_id=item_id)

        url = "{host}/api/{version}/tenders/{tender_id}/awards/{award_id}/documents".format(
            host=API_HOST,
            version=API_VERSION,
            award_id=item_id,
            tender_id=tender_id,
        )

        requests_mock.head.assert_called_once_with(
            url,
            timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            headers={
                'Authorization': 'Bearer {}'.format(API_TOKEN),
                'User-agent': 'prozorro_tasks',
            }
        )
        requests_mock.post.assert_called_once_with(
            url,
            json={'data': data},
            cookies={"SERVER_ID": "YOUR_MOMS_LAPTOP"},
            timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            headers={
                'Authorization': 'Bearer {}'.format(API_TOKEN),
                'User-agent': 'prozorro_tasks',
            }
        )

    @patch("tasks_utils.tasks.save_task_result")
    @patch("tasks_utils.tasks.get_task_result")
    def test_exception_post_403(self, get_task_result_mock, save_task_result_mock):
        get_task_result_mock.return_value = None
        tender_id = "a" * 32
        item_name = "award"
        item_id = "f" * 32
        data = {
            "url": "https://public-docs-sandbox.prozorro.gov.ua/get/3b29a",
            "title": "26591010101017J1603101100000000111220172659.KVT",
            "hash": "md5:73ab99ea2d04a128ac0220ac7bb517b7",
            "format": "text/plain"
        }

        with patch("tasks_utils.tasks.requests") as requests_mock:
            requests_mock.head.return_value = MagicMock(
                status_code=200, cookies={"SERVER_ID": "1" * 32}
            )
            requests_mock.post.return_value = MagicMock(
                status_code=403,
                json={"errors": [
                    {
                        "location": "body",
                        "name": "data",
                        "description": "Can't add document in current (complete) tender status"
                    }
                ]}
            )
            attach_doc_to_tender(data=data, tender_id=tender_id, item_name=item_name, item_id=item_id)

        url = "{host}/api/{version}/tenders/{tender_id}/awards/{award_id}/documents".format(
            host=API_HOST,
            version=API_VERSION,
            award_id=item_id,
            tender_id=tender_id,
        )
        requests_mock.head.assert_called_once_with(
            url,
            timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            headers={
                'Authorization': 'Bearer {}'.format(API_TOKEN),
                'User-agent': 'prozorro_tasks',
            }
        )
        requests_mock.post.assert_called_once_with(
            url,
            json={'data': data},
            cookies={"SERVER_ID": "1" * 32},
            timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            headers={
                'Authorization': 'Bearer {}'.format(API_TOKEN),
                'User-agent': 'prozorro_tasks',
            }
        )
        save_task_result_mock.assert_not_called()


class DSUploadTestCase(unittest.TestCase):

    @patch("tasks_utils.tasks.attach_doc_to_tender")
    @patch("tasks_utils.tasks.get_task_result")
    @patch("tasks_utils.tasks.upload_to_doc_service.retry")
    def test_exception(self, retry_mock, get_task_result_mock, attach_doc_to_tender_mock):
        retry_mock.side_effect = Retry
        get_task_result_mock.return_value = None

        tender_id = "a" * 32
        item_name = "award"
        item_id = "f" * 32
        name = "26591010101017J1603101100000000111220172659.KVT"
        data = "aGVsbG8="

        with patch("tasks_utils.tasks.requests") as requests_mock:
            requests_mock.post.side_effect = requests.exceptions.ConnectionError

            with self.assertRaises(Retry):
                upload_to_doc_service(
                    name=name, content=data, doc_type="",
                    tender_id=tender_id, item_name=item_name, item_id=item_id
                )

        requests_mock.post.assert_called_once_with(
            '{host}/upload'.format(host=DS_HOST),
            auth=(DS_USER, DS_PASSWORD),
            timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            files={'file': (name, b"hello")},
            headers={'User-agent': 'prozorro_tasks'},
        )
        attach_doc_to_tender_mock.assert_not_called()

    @patch("tasks_utils.tasks.attach_doc_to_tender")
    @patch("tasks_utils.tasks.get_task_result")
    def test_error(self, get_task_result_mock, attach_doc_to_tender_mock):
        get_task_result_mock.return_value = None

        tender_id = "a" * 32
        item_name = "award"
        item_id = "f" * 32
        name = "26591010101017J1603101100000000111220172659.KVT"
        data = "aGVsbG8="

        with patch("tasks_utils.tasks.requests") as requests_mock:
            requests_mock.post.return_value = MagicMock(status_code=500, text="Unexpected smt")

            with self.assertRaises(Retry):
                upload_to_doc_service(
                    name=name, content=data, doc_type="",
                    tender_id=tender_id, item_name=item_name, item_id=item_id
                )

        requests_mock.post.assert_called_once_with(
            '{host}/upload'.format(host=DS_HOST),
            auth=(DS_USER, DS_PASSWORD),
            timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            files={'file': (name, b"hello")},
            headers={'User-agent': 'prozorro_tasks'},
        )
        attach_doc_to_tender_mock.assert_not_called()

    @patch("tasks_utils.tasks.attach_doc_to_tender")
    @patch("tasks_utils.tasks.save_task_result")
    @patch("tasks_utils.tasks.get_task_result")
    def test_success(self, get_task_result_mock, save_task_result_mock, attach_doc_to_tender_mock):
        get_task_result_mock.return_value = None

        tender_id = "a" * 32
        item_name = "award"
        item_id = "f" * 32
        doc_type = "useless_bytes"
        data = "aGk="
        name = "26591010101017J1603101100000000111220172659.KVT"

        with patch("tasks_utils.tasks.requests") as requests_mock:
            file_data = {
                "url": "https://localhost/get/123?KeyID=123&Signature=QQQ",
                "title": name,
                "hash": "md5:9af9e74cfa0e6f4438008ef7268a3716",
                "format": "application/octet-stream"
            }
            requests_mock.post.return_value = MagicMock(
                status_code=200,
                json=lambda: {
                    "get_url": "https://localhost/get/123?KeyID=123&Expires=1552926631&Signature=QQQ",
                    "data": file_data
                }
            )

            upload_to_doc_service(
                name=name, content=data, doc_type=doc_type,
                tender_id=tender_id, item_name=item_name, item_id=item_id
            )

        requests_mock.post.assert_called_once_with(
            '{host}/upload'.format(host=DS_HOST),
            auth=(DS_USER, DS_PASSWORD),
            timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            files={'file': (name, b"hi")},
            headers={'User-agent': 'prozorro_tasks'},
        )
        attach_doc_to_tender_mock.delay.assert_called_once_with(
            item_name="award",
            item_id='f' * 32,
            data=file_data,
            tender_id='a' * 32
        )
        get_task_result_mock.assert_called_once_with(
            upload_to_doc_service,
            (name, data, doc_type, tender_id, item_name, item_id)
        )
        save_task_result_mock.assert_called_once_with(
            upload_to_doc_service,
            file_data,
            (name, data, doc_type, tender_id, item_name, item_id)
        )


def _tender_with_requirement_response(document_type="registerUSR", evidences=None, eligible_evidences=None):
    if eligible_evidences is None:
        eligible_evidences = [{"title": "", "type": "statement"}]
    return {
        "awards": [{
            "id": "award_id",
            "bid_id": "bid_id",
            "documents": [{"id": "document_id", "title": "edr.yaml", "documentType": document_type}],
        }],
        "bids": [{
            "id": "bid_id",
            "requirementResponses": [{
                "id": "rr_id",
                "requirement": {"id": "requirement_id"},
                "evidences": evidences,
            }],
        }],
        "criteria": [{
            "classification": {"id": "CRITERION.EXCLUSION.NATIONAL.OTHER"},
            "requirementGroups": [{
                "requirements": [{"id": "requirement_id", "eligibleEvidences": eligible_evidences}],
            }],
        }],
    }


class AttachEvidenceTestCase(unittest.TestCase):

    def setUp(self):
        self.tender_id = "a" * 32
        self.award_id = "award_id"
        self.document_id = "document_id"
        self.get_tender_url = "{host}/api/{version}/tenders/{tender_id}".format(
            host=PUBLIC_API_HOST, version=API_VERSION, tender_id=self.tender_id,
        )

    @patch("tasks_utils.tasks.attach_evidence.retry")
    def test_get_tender_exception(self, retry_mock):
        retry_mock.side_effect = Retry
        with patch("tasks_utils.tasks.requests") as requests_mock:
            requests_mock.get.side_effect = requests.exceptions.ConnectionError

            with self.assertRaises(Retry):
                attach_evidence(tender_id=self.tender_id, award_id=self.award_id, document_id=self.document_id)

        requests_mock.get.assert_called_once_with(
            self.get_tender_url,
            headers={'User-agent': 'prozorro_tasks'},
            timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
        )

    @patch("tasks_utils.tasks.attach_evidence.retry")
    def test_get_tender_bad_status(self, retry_mock):
        retry_mock.side_effect = Retry
        with patch("tasks_utils.tasks.requests") as requests_mock:
            requests_mock.get.return_value = MagicMock(status_code=500, headers={})

            with self.assertRaises(Retry):
                attach_evidence(tender_id=self.tender_id, award_id=self.award_id, document_id=self.document_id)

        retry_mock.assert_called_once_with(countdown=DEFAULT_RETRY_AFTER)

    def test_award_missing(self):
        with patch("tasks_utils.tasks.requests") as requests_mock:
            requests_mock.get.return_value = MagicMock(
                status_code=200, json=lambda: {"data": {"awards": [], "bids": [], "criteria": []}}
            )

            attach_evidence(tender_id=self.tender_id, award_id=self.award_id, document_id=self.document_id)

        requests_mock.head.assert_not_called()
        requests_mock.post.assert_not_called()

    @patch("tasks_utils.tasks.attach_evidence.retry")
    def test_document_missing_retries(self, retry_mock):
        retry_mock.side_effect = Retry
        with patch("tasks_utils.tasks.requests") as requests_mock:
            requests_mock.get.return_value = MagicMock(
                status_code=200,
                json=lambda: {"data": {"awards": [{"id": self.award_id, "documents": []}], "bids": [], "criteria": []}}
            )

            with self.assertRaises(Retry):
                attach_evidence(tender_id=self.tender_id, award_id=self.award_id, document_id=self.document_id)

        retry_mock.assert_called_once_with(countdown=DEFAULT_RETRY_AFTER)
        requests_mock.post.assert_not_called()

    def test_bid_missing(self):
        tender = _tender_with_requirement_response()
        tender["bids"] = []
        with patch("tasks_utils.tasks.requests") as requests_mock:
            requests_mock.get.return_value = MagicMock(status_code=200, json=lambda: {"data": tender})

            attach_evidence(tender_id=self.tender_id, award_id=self.award_id, document_id=self.document_id)

        requests_mock.head.assert_not_called()
        requests_mock.post.assert_not_called()

    def test_requirement_response_missing(self):
        tender = _tender_with_requirement_response()
        tender["criteria"][0]["classification"]["id"] = "CRITERION.OTHER"
        with patch("tasks_utils.tasks.requests") as requests_mock:
            requests_mock.get.return_value = MagicMock(status_code=200, json=lambda: {"data": tender})

            attach_evidence(tender_id=self.tender_id, award_id=self.award_id, document_id=self.document_id)

        requests_mock.head.assert_not_called()
        requests_mock.post.assert_not_called()

    def test_requirement_not_eligible_for_statement_evidence(self):
        tender = _tender_with_requirement_response(
            eligible_evidences=[{"title": "some doc", "type": "document"}]
        )
        with patch("tasks_utils.tasks.requests") as requests_mock:
            requests_mock.get.return_value = MagicMock(status_code=200, json=lambda: {"data": tender})

            attach_evidence(tender_id=self.tender_id, award_id=self.award_id, document_id=self.document_id)

        requests_mock.head.assert_not_called()
        requests_mock.post.assert_not_called()

    def test_evidence_already_attached(self):
        tender = _tender_with_requirement_response(
            evidences=[{"relatedDocument": {"id": self.document_id}}]
        )
        with patch("tasks_utils.tasks.requests") as requests_mock:
            requests_mock.get.return_value = MagicMock(status_code=200, json=lambda: {"data": tender})

            attach_evidence(tender_id=self.tender_id, award_id=self.award_id, document_id=self.document_id)

        requests_mock.head.assert_not_called()
        requests_mock.post.assert_not_called()

    def test_success(self):
        tender = _tender_with_requirement_response()
        with patch("tasks_utils.tasks.requests") as requests_mock:
            requests_mock.get.return_value = MagicMock(status_code=200, json=lambda: {"data": tender})
            requests_mock.head.return_value = MagicMock(cookies={"SERVER_ID": "YOUR_MOMS_LAPTOP"})
            requests_mock.post.return_value = MagicMock(status_code=201)

            attach_evidence(tender_id=self.tender_id, award_id=self.award_id, document_id=self.document_id)

        evidence_url = (
            "{host}/api/{version}/tenders/{tender_id}/bids/{bid_id}/requirement_responses/{rr_id}/evidences"
        ).format(host=API_HOST, version=API_VERSION, tender_id=self.tender_id, bid_id="bid_id", rr_id="rr_id")

        requests_mock.head.assert_called_once_with(
            evidence_url,
            timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            headers={
                'Authorization': 'Bearer {}'.format(API_TOKEN),
                'User-agent': 'prozorro_tasks',
            }
        )
        requests_mock.post.assert_called_once_with(
            evidence_url,
            json={"data": {
                "type": "statement",
                "relatedDocument": {
                    "id": self.document_id,
                    "title": "edr.yaml",
                },
            }},
            headers={
                'Authorization': 'Bearer {}'.format(API_TOKEN),
                'User-agent': 'prozorro_tasks',
            },
            cookies={"SERVER_ID": "YOUR_MOMS_LAPTOP"},
            timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
        )

    @patch("tasks_utils.tasks.attach_evidence.retry")
    def test_post_bad_status(self, retry_mock):
        retry_mock.side_effect = Retry
        tender = _tender_with_requirement_response()
        with patch("tasks_utils.tasks.requests") as requests_mock:
            requests_mock.get.return_value = MagicMock(status_code=200, json=lambda: {"data": tender})
            requests_mock.head.return_value = MagicMock(cookies={"SERVER_ID": "YOUR_MOMS_LAPTOP"})
            requests_mock.post.return_value = MagicMock(status_code=422, text="Unexpected smt", headers={})

            with self.assertRaises(Retry):
                attach_evidence(tender_id=self.tender_id, award_id=self.award_id, document_id=self.document_id)

        retry_mock.assert_called_once_with(countdown=DEFAULT_RETRY_AFTER)
