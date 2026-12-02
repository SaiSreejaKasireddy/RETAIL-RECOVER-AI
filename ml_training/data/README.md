# Synthetic complaint category demonstration data

`complaint_categories_synthetic.csv` contains 180 fictional complaint examples: 30 for each category in the initial category taxonomy. The examples were written for a reproducible Phase 6A training demonstration. They are not real customer complaints, historical business data, or a representative sample of customer language.

The dataset is intentionally small and category wording is relatively distinct. Metrics produced from its stratified split describe only this synthetic dataset and must not be presented as real-world accuracy or used to justify automated customer decisions.

## Category labels

- `delivery_delay`: an order or parcel arrived later than expected.
- `damaged_product`: the product arrived physically damaged.
- `product_defect`: the product is faulty or fails during ordinary use.
- `refund_payment`: a charge, payment, refund, or billing amount is wrong or unresolved.
- `wrong_or_missing_item`: an order contains the wrong item or is missing an item.
- `customer_service`: the primary complaint is about the support or service experience.

## Labelling genuine complaints

Before using genuine data, define and train annotators on the category definitions above. Label the primary reason for each complaint; resolve multi-issue and ambiguous cases with a documented review process rather than silently guessing. Keep personal and payment information out of training exports, preserve provenance and consent requirements, and retain reviewed labels separately from model predictions.

Build evaluation splits that prevent near-duplicate complaints from leaking across train and test data. Where feasible, split by customer and time period, then report performance on a separately reviewed real-world holdout set. Revisit the taxonomy and relabel when examples do not fit these categories.

## Training

From `backend`, run:

```powershell
.\.venv\Scripts\python.exe -m app.ml.train_category_classifier
```

The command writes a local joblib model and JSON evaluation report under `backend/app/ml/artifacts/`. These are generated demonstration artifacts, not production-approved models.
