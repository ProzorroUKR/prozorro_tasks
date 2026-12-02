from celery_worker.celery import app, formatter
from celery.utils.log import get_task_logger
from environment_settings import (
    API_HOST, API_TOKEN, API_VERSION, PUBLIC_API_HOST,
    DS_HOST, DS_USER, DS_PASSWORD, CONNECT_TIMEOUT, READ_TIMEOUT, DEFAULT_RETRY_AFTER,
)
from tasks_utils.settings import RETRY_REQUESTS_EXCEPTIONS, DEFAULT_HEADERS
from tasks_utils.results_db import (
    get_task_result,
    save_task_result,
)
import requests
import base64


logger = get_task_logger(__name__)


ATTACH_DOC_MAX_RETRIES = 100

EVIDENCE_DOC_TYPE_CLASSIFICATIONS = {
    "register": "CRITERION.EXCLUSION.CONVICTIONS.CORRUPTION",
    "registerUSR": "CRITERION.EXCLUSION.NATIONAL.OTHER",
}


@app.task(bind=True)
@formatter.omit(["content"])
def upload_to_doc_service(self, name, content, doc_type, tender_id,
                          item_name, item_id, decode_data=True, update_exist=False):

    # check if the file has been already uploaded
    # will retry the task until mongodb returns either doc or None
    task_args = name, content, doc_type, tender_id, item_name, item_id
    result = get_task_result(self, task_args)
    if decode_data:
        content = base64.b64decode(content)

    if result is None:
        try:
            response = requests.post(
                '{host}/upload'.format(host=DS_HOST),
                auth=(DS_USER, DS_PASSWORD),
                timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
                files={'file': (name, content)},
                headers=DEFAULT_HEADERS
            )
        except RETRY_REQUESTS_EXCEPTIONS as exc:
            logger.exception(exc, extra={"MESSAGE_ID": "POST_DOC_API_ERROR"})
            raise self.retry(exc=exc)
        else:
            if response.status_code != 200:
                logger.error(
                    "Incorrect upload status for doc {}".format(name),
                    extra={
                        "MESSAGE_ID": "POST_DOC_API_ERROR",
                        "STATUS_CODE": response.status_code,
                    })
                raise self.retry(countdown=response.headers.get('Retry-After', DEFAULT_RETRY_AFTER))

            response_json = response.json()
            result = response_json["data"]
            result["documentType"] = doc_type

            # save response to mongodb, so that the file won't be uploaded again
            # fail silently: if mongodb isn't available, the task will neither fail nor retry
            # in worst case there might be a duplicate attached to the tender
            uid = save_task_result(self, result, task_args)
            logger.info("Saved document with uid {} for {} {} {}".format(
                uid, tender_id, item_name, item_id),
                extra={"MESSAGE_ID": "SAVE_UPLOAD_DOC_RESULTS_SUCCESS"}
            )

    attach_doc_to_tender.delay(
        data=result,
        tender_id=tender_id,
        item_name=item_name,
        item_id=item_id,
    )


@app.task(bind=True, max_retries=ATTACH_DOC_MAX_RETRIES)
def attach_doc_to_tender(self, data, tender_id, item_name, item_id, update_exist=False):

    task_args = data, tender_id, item_name, item_id
    result = get_task_result(self, task_args)
    if result:
        logger.info("File has been already attached to the tender: {} {} {}".format(
            tender_id, item_name, item_id), extra={"MESSAGE_ID": "DOC_ALREADY_ATTACHED"})
    else:

        url = "{host}/api/{version}/tenders/{tender_id}/{item_name}s/{item_id}/documents".format(
            host=API_HOST,
            version=API_VERSION,
            tender_id=tender_id,
            item_name=item_name,
            item_id=item_id,
            headers=DEFAULT_HEADERS,
        )
        # get SERVER_ID cookie
        try:
            head_response = requests.head(
                url,
                timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
                headers={
                    'Authorization': 'Bearer {}'.format(API_TOKEN),
                    **DEFAULT_HEADERS,
                }
            )
        except RETRY_REQUESTS_EXCEPTIONS as exc:
            logger.exception(exc, extra={"MESSAGE_ID": "ATTACH_DOC_HEAD_ERROR"})
            raise self.retry(exc=exc)
        else:
            # post document
            try:
                response = requests.post(
                    url,
                    json={'data': data},
                    timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
                    headers={
                        'Authorization': 'Bearer {}'.format(API_TOKEN),
                        **DEFAULT_HEADERS,
                    },
                    cookies=head_response.cookies,
                )
            except RETRY_REQUESTS_EXCEPTIONS as exc:
                logger.exception(exc, extra={"MESSAGE_ID": "ATTACH_DOC_POST_ERROR"})
                raise self.retry(exc=exc)
            else:
                # handle response code
                if response.status_code == 422:
                    logger.error("Incorrect document data while attaching doc {} to tender {}: {}".format(
                        data["title"], tender_id, response.text
                    ), extra={"MESSAGE_ID": "ATTACH_DOC_DATA_ERROR"})
                elif response.status_code == 403:
                    logger.warning(
                        "Can't upload document: {}".format(response.text),
                        extra={
                            "MESSAGE_ID": "ATTACH_DOC_UNSUCCESSFUL_STATUS",
                            "STATUS_CODE": response.status_code,
                        })
                elif response.status_code != 201:
                    logger.warning("Incorrect upload status while attaching doc {} to tender {}: {}".format(
                        data["title"], tender_id, response.text
                    ), extra={"MESSAGE_ID": "ATTACH_DOC_UNSUCCESSFUL_STATUS", "STATUS_CODE": response.status_code})
                    raise self.retry(countdown=response.headers.get('Retry-After', DEFAULT_RETRY_AFTER))
                else:
                    uid = save_task_result(self, True, task_args)
                    logger.info(
                        "File attached uid={} for {} {} {}".format(uid, tender_id, item_name, item_id),
                        extra={"MESSAGE_ID": "SUCCESSFUL_DOC_ATTACHED"}
                    )
                    if item_name == "award" and data.get("documentType") in EVIDENCE_DOC_TYPE_CLASSIFICATIONS:
                        document_id = response.json()["data"]["id"]
                        attach_evidence.delay(
                            tender_id=tender_id,
                            award_id=item_id,
                            document_id=document_id,
                        )


@app.task(bind=True, max_retries=ATTACH_DOC_MAX_RETRIES)
def attach_evidence(self, tender_id, award_id, document_id):
    url = "{host}/api/{version}/tenders/{tender_id}".format(
        host=PUBLIC_API_HOST,
        version=API_VERSION,
        tender_id=tender_id,
    )
    try:
        response = requests.get(
            url,
            headers=DEFAULT_HEADERS,
            timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
        )
    except RETRY_REQUESTS_EXCEPTIONS as exc:
        logger.exception(exc, extra={"MESSAGE_ID": "ATTACH_EVIDENCE_GET_TENDER_ERROR"})
        raise self.retry(exc=exc)

    if response.status_code != 200:
        logger.error(
            "Unexpected status code {} while getting tender {}".format(response.status_code, tender_id),
            extra={"MESSAGE_ID": "ATTACH_EVIDENCE_GET_TENDER_CODE_ERROR", "STATUS_CODE": response.status_code}
        )
        raise self.retry(countdown=response.headers.get('Retry-After', DEFAULT_RETRY_AFTER))

    tender = response.json()["data"]

    award = next((a for a in tender.get("awards", []) if a["id"] == award_id), None)
    if not award:
        logger.error("Award {} is missed in tender {}".format(award_id, tender_id),
                     extra={"MESSAGE_ID": "ATTACH_EVIDENCE_AWARD_MISSED"})
        return

    document = next((d for d in award.get("documents", []) if d["id"] == document_id), None)
    if not document:
        logger.warning("Document {} is not yet in award {} documents".format(document_id, award_id),
                        extra={"MESSAGE_ID": "ATTACH_EVIDENCE_DOCUMENT_MISSED"})
        raise self.retry(countdown=DEFAULT_RETRY_AFTER)

    classification_id = EVIDENCE_DOC_TYPE_CLASSIFICATIONS[document["documentType"]]

    bid = next((b for b in tender.get("bids", []) if b["id"] == award["bid_id"]), None)
    if not bid:
        logger.error("Bid {} is missed in tender {}".format(award["bid_id"], tender_id),
                     extra={"MESSAGE_ID": "ATTACH_EVIDENCE_BID_MISSED"})
        return

    requirement_classifications = {}
    statement_evidence_requirement_ids = set()
    for criterion in tender.get("criteria", []):
        criterion_classification_id = (criterion.get("classification") or {}).get("id")
        for group in criterion.get("requirementGroups", []):
            for requirement in group.get("requirements", []):
                requirement_classifications[requirement["id"]] = criterion_classification_id
                if any(
                    evidence.get("type") == "statement"
                    for evidence in (requirement.get("eligibleEvidences") or [])
                ):
                    statement_evidence_requirement_ids.add(requirement["id"])

    requirement_responses = [
        rr for rr in bid.get("requirementResponses", [])
        if requirement_classifications.get(rr["requirement"]["id"]) == classification_id
        and rr["requirement"]["id"] in statement_evidence_requirement_ids
    ]
    if not requirement_responses:
        logger.warning(
            "No requirementResponse with eligible statement evidence for classification {} in bid {}".format(
                classification_id, bid["id"]
            ), extra={"MESSAGE_ID": "ATTACH_EVIDENCE_REQUIREMENT_RESPONSE_MISSED"}
        )
        return

    for requirement_response in requirement_responses:
        if any((e.get("relatedDocument") or {}).get("id") == document_id
               for e in (requirement_response.get("evidences") or [])):
            logger.info("Evidence for document {} is already attached".format(document_id),
                        extra={"MESSAGE_ID": "ATTACH_EVIDENCE_ALREADY_ATTACHED"})
            continue

        evidence_url = (
            "{host}/api/{version}/tenders/{tender_id}/bids/{bid_id}"
            "/requirement_responses/{rr_id}/evidences"
        ).format(
            host=API_HOST,
            version=API_VERSION,
            tender_id=tender_id,
            bid_id=bid["id"],
            rr_id=requirement_response["id"],
        )
        try:
            head_response = requests.head(
                evidence_url,
                timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
                headers={
                    'Authorization': 'Bearer {}'.format(API_TOKEN),
                    **DEFAULT_HEADERS,
                }
            )
        except RETRY_REQUESTS_EXCEPTIONS as exc:
            logger.exception(exc, extra={"MESSAGE_ID": "ATTACH_EVIDENCE_HEAD_ERROR"})
            raise self.retry(exc=exc)

        try:
            post_response = requests.post(
                evidence_url,
                json={"data": {
                    "type": "statement",
                    "relatedDocument": {
                        "id": document_id,
                        "title": document.get("title"),
                    },
                }},
                headers={
                    'Authorization': 'Bearer {}'.format(API_TOKEN),
                    **DEFAULT_HEADERS,
                },
                cookies=head_response.cookies,
                timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            )
        except RETRY_REQUESTS_EXCEPTIONS as exc:
            logger.exception(exc, extra={"MESSAGE_ID": "ATTACH_EVIDENCE_POST_ERROR"})
            raise self.retry(exc=exc)

        if post_response.status_code != 201:
            logger.error(
                "Unsuccessful status code while attaching evidence {}: {} {}".format(
                    document_id, post_response.status_code, post_response.text
                ), extra={"MESSAGE_ID": "ATTACH_EVIDENCE_POST_STATUS_ERROR", "STATUS_CODE": post_response.status_code}
            )
            raise self.retry(countdown=post_response.headers.get('Retry-After', DEFAULT_RETRY_AFTER))

        logger.info(
            "Attached evidence for document {} to requirementResponse {}".format(
                document_id, requirement_response["id"]
            ),
            extra={"MESSAGE_ID": "ATTACH_EVIDENCE_SUCCESS"}
        )
