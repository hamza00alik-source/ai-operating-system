"""Fail-closed permission policy for company actions."""
from enum import StrEnum
class Action(StrEnum):
 READ="read"; RESEARCH="research"; CREATE_DRAFT="create_draft"; MODIFY_INTERNAL="modify_internal"
 PUBLISH="publish"; SPEND="spend"; CUSTOMER_COMMITMENT="customer_commitment"; CONTACT_CUSTOMER="contact_customer"; REFUND="refund"; PROD_CHANGE="production_change"
OWNER_APPROVAL_REQUIRED={Action.PUBLISH,Action.SPEND,Action.CUSTOMER_COMMITMENT,Action.CONTACT_CUSTOMER,Action.REFUND,Action.PROD_CHANGE}
def permission_decision(action:Action, owner_approved:bool=False)->str:
 if action in OWNER_APPROVAL_REQUIRED and not owner_approved:return "approval_required"
 return "allowed"
