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
  "Access-Control-Allow-Methods": "OPTIONS,DELETE",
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
    cognito.admin_set_user_mfa_preference(
      UserPoolId=USER_POOL,
      Username=membershipNumber,
      SoftwareTokenMfaSettings={
        "Enabled": False,
        "PreferredMfa": False
      }
    )
    logger.info(f"Disabled TOTP MFA for user {membershipNumber}")
  except cognito.exceptions.UserNotFoundException:
    logger.info(f"Cognito user {membershipNumber} not found")
    return {
      "statusCode": 404,
      "headers": headers,
      "body": json.dumps({"message": "User not found"})
    }
  except Exception as e:
    logger.error(f"Failed to reset MFA for {membershipNumber}: {str(e)}")
    return {
      "statusCode": 500,
      "headers": headers,
      "body": json.dumps({"message": "Failed to reset MFA"})
    }

  try:
    cognito.admin_user_global_sign_out(
      UserPoolId=USER_POOL,
      Username=membershipNumber
    )
    logger.info(f"Signed out active sessions for user {membershipNumber}")
  except Exception as e:
    logger.warning(f"MFA reset succeeded, but failed to globally sign out {membershipNumber}: {str(e)}")

  # TODO: Is the return here useful?
  return {
    "statusCode": 200,
    "headers": headers,
    "body": json.dumps({
      "enabled": False,
      "preferred": None,
      "methods": []
    })
  }
