from enum import StrEnum


class ComplaintCategory(StrEnum):
    DELIVERY_DELAY = "delivery_delay"
    DAMAGED_PRODUCT = "damaged_product"
    PRODUCT_DEFECT = "product_defect"
    REFUND_PAYMENT = "refund_payment"
    WRONG_OR_MISSING_ITEM = "wrong_or_missing_item"
    CUSTOMER_SERVICE = "customer_service"


CATEGORY_LABELS = tuple(category.value for category in ComplaintCategory)
