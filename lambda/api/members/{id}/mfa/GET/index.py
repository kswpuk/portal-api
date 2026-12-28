import boto3
import json
import logging
import os

logger = logging.getLogger()
logger.setLevel(os.getenv("LOG_LEVEL", "INFO").upper())

USER_POOL = os.getenv("USER_POOL")

logger.info(f"USER_POOL = {USER_POOL}")

headers = {
  "Access-Control-Allow-Headers": "Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token",
  "Access-Control-Allow-Methods": "OPTIONS,GET",
  "Access-Control-Allow-Origin": "*"
}

cognito = boto3.client("cognito-idp")


def handler(event, context):
  membershipNumber = (event.get("pathParameters") or {}).get("id")
  if not membershipNumber:
    logger.warning("Unable to get membership number from path")
    return {
      "statusCode": 400,
      "headers": headers,
      "body": json.dumps({"message": "Unable to get membership number from path"})
    }

  try:
    response = cognito.admin_get_user(
      UserPoolId=USER_POOL,
      Username=membershipNumber
    )
  except cognito.exceptions.UserNotFoundException:
    logger.info(f"Cognito user {membershipNumber} not found")
    return {
      "statusCode": 404,
      "headers": headers,
      "body": json.dumps({"message": "User not found"})
    }
  except Exception as e:
    logger.error(f"Failed to fetch MFA status for {membershipNumber}: {str(e)}")
    return {
      "statusCode": 500,
      "headers": headers,
      "body": json.dumps({"message": "Failed to fetch MFA status"})
    }

  methods = response.get("UserMFASettingList", [])
  preferred = response.get("PreferredMfaSetting")
  enabled = "SOFTWARE_TOKEN_MFA" in methods

  return {
    "statusCode": 200,
    "headers": headers,
    "body": json.dumps({
      "enabled": enabled,
      "preferred": preferred,
      "methods": methods
    })
  }
