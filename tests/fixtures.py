"""Made-up records in each city's real column layout. People and companies are invented."""

DC_FEATURES = {"features": [
    {"attributes": {"ISSUE_DATE": 1760356800000, "PERMIT_ID": "B2500001", "PERMIT_TYPE_NAME": "CONSTRUCTION",
                    "PERMIT_SUBTYPE_NAME": "ADDITION ALTERATION REPAIR", "PERMIT_CATEGORY_NAME": "NA",
                    "APPLICATION_STATUS_NAME": "PERMIT ISSUED", "FULL_ADDRESS": "100 EXAMPLE AVE NW, WASHINGTON, DC 20001",
                    "DESC_OF_WORK": "Interior renovation. Call 202-555-0142 or foo@example.com", "PERMIT_APPLICANT": "ROSA TESTOVA; PEARL & ASH BUILDERS LLC",
                    "FEES_PAID": 410, "OWNER_NAME": "TESTOVA, ROSA", "WARD": "6", "LATITUDE": 38.9, "LONGITUDE": -77.0}},
    {"attributes": {"ISSUE_DATE": 1760270400000, "PERMIT_ID": "E2500002", "PERMIT_TYPE_NAME": "SUPPLEMENTAL",
                    "PERMIT_SUBTYPE_NAME": "ELECTRICAL", "PERMIT_CATEGORY_NAME": "NA", "APPLICATION_STATUS_NAME": "COMPLETED",
                    "FULL_ADDRESS": "102 EXAMPLE AVE NW, WASHINGTON, DC 20001",
                    "DESC_OF_WORK": "This permit was issued online.\nhttps://ospi.dcra.dc.gov/ospi/PrintPermit.aspx?param=x",
                    "PERMIT_APPLICANT": "MARCUS FAKEMAN", "FEES_PAID": 79, "OWNER_NAME": "FAKEMAN, MARCUS", "WARD": "6",
                    "LATITUDE": 38.9, "LONGITUDE": -77.0}},
]}

NYC_ROWS = [
    {"job_filing_number": "B00000001-I1", "work_permit": "B00000001-I1-GC", "filing_reason": "Initial Permit",
     "house_no": "10", "street_name": "SAMPLE AVENUE", "borough": "Brooklyn", "work_type": "General Construction",
     "applicant_first_name": "LENA", "applicant_last_name": "OAKFIELD", "applicant_business_name": "OAKFIELD BUILD CO",
     "approved_date": "2025-03-03T00:00:00.000", "issued_date": "2025-03-24T00:00:00.000",
     "job_description": "Convert second floor to two apartments.", "estimated_job_costs": "250000",
     "owner_name": "DEWEY MAPLE", "permit_status": "Permit Issued", "zip_code": "11201", "latitude": "40.69", "longitude": "-73.99"},
    {"job_filing_number": "B00000002-I1", "work_permit": "B00000002-I1-PL", "filing_reason": "Renewal Permit Without Changes",
     "house_no": "12", "street_name": "SAMPLE AVENUE", "borough": "Brooklyn", "work_type": "Plumbing",
     "applicant_business_name": "RIVERBEND PLUMBING LLC", "approved_date": "2023-01-10T00:00:00.000",
     "issued_date": "2025-04-01T00:00:00.000", "job_description": "Replace risers.", "estimated_job_costs": "9000",
     "owner_business_name": "MAPLE HOLDINGS LLC", "permit_status": "Signed-off", "zip_code": "11201"},
]

CHI_ROWS = [
    {"id": "1", "permit_": "900000001", "permit_status": "ACTIVE", "permit_type": "PERMIT - NEW CONSTRUCTION",
     "application_start_date": "2025-01-02T00:00:00.000", "issue_date": "2025-03-03T00:00:00.000", "processing_time": "60",
     "street_number": "500", "street_direction": "N", "street_name": "SAMPLE ST", "work_description": "NEW 3 STORY BUILDING",
     "subtotal_paid": "5200", "reported_cost": "800000", "ward": "42",
     "contact_1_type": "OWNER", "contact_1_name": "HARLAN TESTBERG", "contact_2_type": "CONTRACTOR - GENERAL CONTRACTOR",
     "contact_2_name": "GREYSTONE FAKE BUILDERS INC"},
    {"id": "2", "permit_": "900000002", "permit_status": "COMPLETE", "permit_type": "PERMIT - NEW CONSTRUCTION",
     "application_start_date": "2025-02-02T00:00:00.000", "issue_date": "2025-02-12T00:00:00.000", "processing_time": "10",
     "street_number": "502", "street_direction": "N", "street_name": "SAMPLE ST", "ward": "42"},
]
