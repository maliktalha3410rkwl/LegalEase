"""Legal Source and Statute Reference Service for Pakistan.
Provides authoritative legal references, acts, and official portal links.
All citations reference real Pakistani statutes and regulations.
"""

OFFICIAL_SOURCES = [
    {
        "id": "pakistan_code",
        "name": "Pakistan Code (Federal Laws)",
        "url": "https://pakistancode.gov.pk/",
        "description": "Official federal statute repository maintained by the Ministry of Law and Justice, Government of Pakistan."
    },
    {
        "id": "supreme_court_pk",
        "name": "Supreme Court of Pakistan",
        "url": "https://www.supremecourt.gov.pk/",
        "description": "Apex court judgments, case law repository, and constitutional interpretations."
    },
    {
        "id": "punjab_code",
        "name": "Punjab Laws Online",
        "url": "http://punjablaws.gov.pk/",
        "description": "Provincial legislation repository of the Government of Punjab."
    },
    {
        "id": "sindh_laws",
        "name": "Sindh Laws",
        "url": "http://sindhlaws.gov.pk/",
        "description": "Provincial legislation and ordinances of the Government of Sindh."
    }
]

STATUTES_KNOWLEDGE_BASE = {
    "tenancy": {
        "title": "Tenancy & Rental Laws",
        "federal_ict": {
            "act": "Islamabad Rent Restriction Ordinance, 2001",
            "jurisdiction": "Islamabad Capital Territory (ICT)",
            "key_rules": [
                "Tenancy agreements should be in writing and registered with the Rent Controller.",
                "Fair rent determination and eviction grounds are strictly governed by statutory provisions.",
                "Landlord cannot evict a tenant without an order of the Rent Controller."
            ],
            "official_ref": "https://pakistancode.gov.pk/"
        },
        "punjab": {
            "act": "Punjab Rented Premises Act, 2009",
            "jurisdiction": "Punjab",
            "key_rules": [
                "Mandatory written agreement registered with the Rent Registrar.",
                "Rent increases must follow the rate agreed in the contract; in absence of agreement, statutory norms apply.",
                "Specialized Rent Tribunals adjudicate disputes within strict timelines.",
                "Deposit must be refunded at expiry unless adjusted against documented dues."
            ],
            "official_ref": "http://punjablaws.gov.pk/laws/498.html"
        },
        "sindh": {
            "act": "Sindh Rented Premises Ordinance, 1979",
            "jurisdiction": "Sindh",
            "key_rules": [
                "Agreements should preferably be registered.",
                "Automatic 10% rent escalation every three years in absence of contrary agreement (Section 8).",
                "Eviction only on recognized grounds: default in payment, personal bona fide need, or expiry of fixed term."
            ],
            "official_ref": "http://sindhlaws.gov.pk/"
        },
        "kpk": {
            "act": "Khyber Pakhtunkhwa Rented Premises Act, 2014",
            "jurisdiction": "Khyber Pakhtunkhwa",
            "key_rules": [
                "Mandatory written agreement registered with the Rent Registrar.",
                "Speedy disposal of rent disputes by Rent Tribunals within four months."
            ],
            "official_ref": "https://pakistancode.gov.pk/"
        }
    },
    "employment": {
        "title": "Employment & Labor Regulations",
        "standing_orders": {
            "act": "Industrial and Commercial Employment (Standing Orders) Ordinance, 1968",
            "jurisdiction": "Federal / Provincial adaptations",
            "key_rules": [
                "Applies to industrial and commercial establishments employing 20 or more workers.",
                "Mandatory written appointment letters stating terms, job category, and wages.",
                "Probation period is typically three months.",
                "Termination of permanent workers requires one month's written notice or pay in lieu.",
                "Misconduct inquiries require a formal charge sheet and fair opportunity of defense."
            ]
        },
        "shops": {
            "act": "Provincial Shops and Establishments Acts (e.g. Punjab/Sindh 1969)",
            "jurisdiction": "All Provinces",
            "key_rules": [
                "Regulates working hours (typically 48 hours per week max without overtime).",
                "Mandatory weekly holidays, paid casual leave, and annual earned leave.",
                "Overtime compensation at double the ordinary wage rate."
            ]
        },
        "wages": {
            "act": "Payment of Wages Act, 1936 & Minimum Wages Ordinances",
            "jurisdiction": "All Provinces",
            "key_rules": [
                "Wages must be disbursed within 7 to 10 days of the wage period end.",
                "Payment must be in legal tender or direct bank transfer.",
                "Unauthorized deductions are strictly illegal."
            ]
        }
    },
    "contracts": {
        "title": "Contracts & Commercial Agreements",
        "contract_act": {
            "act": "Contract Act, 1872",
            "jurisdiction": "All Pakistan",
            "key_rules": [
                "An agreement enforceable by law is a contract (Section 2(h)).",
                "Free consent of competent parties with lawful consideration and lawful object is mandatory (Section 10).",
                "Agreements in restraint of trade, legal proceedings, or marriage are void (Sections 27-28).",
                "Breach of contract entitles the injured party to reasonable compensation (Section 73-74)."
            ],
            "official_ref": "https://pakistancode.gov.pk/english/UY2FqaJw1-apaUY2XaNl-ap%2F"
        },
        "partnership": {
            "act": "Partnership Act, 1932",
            "jurisdiction": "All Pakistan",
            "key_rules": [
                "Partnership is the relation between persons who have agreed to share the profits of a business carried on by all or any of them.",
                "Registration with the Registrar of Firms is required to institute suits enforcing contract rights (Section 69)."
            ]
        },
        "sale_of_goods": {
            "act": "Sale of Goods Act, 1930",
            "jurisdiction": "All Pakistan",
            "key_rules": [
                "Governs contracts for transfer of property in goods for a price.",
                "Distinguishes between conditions (vital terms) and warranties (collateral terms)."
            ]
        }
    },
    "formalities": {
        "title": "Legal Formalities & Execution",
        "stamp_act": {
            "act": "Stamp Act, 1899 & Provincial Schedule Adjustments",
            "jurisdiction": "All Provinces",
            "key_rules": [
                "Legal documents (deeds, agreements, bonds, affidavits) must be written on non-judicial stamp paper of prescribed valuation to be admissible in court.",
                "Deficiently stamped documents may be impounded under Section 35 until penalty is paid."
            ]
        },
        "registration_act": {
            "act": "Registration Act, 1908",
            "jurisdiction": "All Pakistan",
            "key_rules": [
                "Section 17 makes registration compulsory for instruments affecting immovable property of value PKR 100 or upward, leases exceeding one year, and gifts.",
                "Unregistered documents where registration is compulsory cannot affect immovable property or be received in evidence under Section 49."
            ]
        },
        "affidavits": {
            "act": "Oaths Act, 1873 & High Court Rules & Orders",
            "jurisdiction": "All Pakistan",
            "key_rules": [
                "Affidavits must be sworn before an authorized Oath Commissioner, Notary Public, or Magistrate.",
                "False statements in an affidavit attract criminal liability for perjury under Sections 191-193 of the Pakistan Penal Code (PPC)."
            ]
        }
    }
}


def find_relevant_statutes(query: str, category: str = None, jurisdiction: str = None):
    """Retrieve relevant statute references for a legal query."""
    q = query.lower()
    matches = []

    cat_map = {
        "rental": "tenancy",
        "tenancy": "tenancy",
        "lease": "tenancy",
        "landlord": "tenancy",
        "tenant": "tenancy",
        "employment": "employment",
        "job": "employment",
        "salary": "employment",
        "resignation": "employment",
        "labor": "employment",
        "contract": "contracts",
        "agreement": "contracts",
        "nda": "contracts",
        "partnership": "contracts",
        "business": "contracts",
        "affidavit": "formalities",
        "stamp": "formalities",
        "registration": "formalities"
    }

    selected_category = category.lower() if category else None
    if not selected_category:
        for k, v in cat_map.items():
            if k in q:
                selected_category = v
                break

    if selected_category and selected_category in STATUTES_KNOWLEDGE_BASE:
        cat_data = STATUTES_KNOWLEDGE_BASE[selected_category]
        for key, val in cat_data.items():
            if key == "title":
                continue
            if isinstance(val, dict):
                matches.append(val)
    else:
        # Include general Contract Act and Formalities
        matches.append(STATUTES_KNOWLEDGE_BASE["contracts"]["contract_act"])
        matches.append(STATUTES_KNOWLEDGE_BASE["formalities"]["stamp_act"])

    return matches
