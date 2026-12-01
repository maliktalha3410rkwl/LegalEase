"""Document Service for LegalEase PK.
Handles drafting templates, text compilation, DOCX export, and PDF export
with native Unicode and RTL support for Urdu and English.
"""

import io
import os
from datetime import datetime
from typing import Dict, Any, Tuple
from docx import Document as DocxDocument
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# Urdu text shaping
import arabic_reshaper
from bidi.algorithm import get_display

DOCUMENT_TYPES = {
    'rental_agreement': {
        'name_en': 'Rental Agreement (Tenancy Contract)',
        'name_ur': 'کرایہ نامہ معاہدہ (رہائشی یا تجارتی)',
        'category': 'Property & Tenancy',
        'fields': [
            {'name': 'landlord_name', 'label_en': 'Landlord Name', 'label_ur': 'مالک مکان کا نام', 'type': 'text', 'required': True},
            {'name': 'landlord_cnic', 'label_en': 'Landlord CNIC', 'label_ur': 'مالک کا شناختی کارڈ نمبر', 'type': 'text', 'placeholder': '35201-XXXXXXX-X', 'required': True},
            {'name': 'tenant_name', 'label_en': 'Tenant Name', 'label_ur': 'کرایہ دار کا نام', 'type': 'text', 'required': True},
            {'name': 'tenant_cnic', 'label_en': 'Tenant CNIC', 'label_ur': 'کرایہ دار کا شناختی کارڈ نمبر', 'type': 'text', 'placeholder': '35201-XXXXXXX-X', 'required': True},
            {'name': 'property_address', 'label_en': 'Property Address', 'label_ur': 'جائیداد کا مکمل پتہ', 'type': 'textarea', 'required': True},
            {'name': 'monthly_rent', 'label_en': 'Monthly Rent (PKR)', 'label_ur': 'ماہانہ کرایہ (روپے)', 'type': 'number', 'required': True},
            {'name': 'security_deposit', 'label_en': 'Security Deposit (PKR)', 'label_ur': 'سیکیورٹی ڈپازٹ (روپے)', 'type': 'number', 'required': True},
            {'name': 'start_date', 'label_en': 'Tenancy Start Date', 'label_ur': 'آغاز کرایہ داری کی تاریخ', 'type': 'date', 'required': True},
            {'name': 'duration_months', 'label_en': 'Duration (Months)', 'label_ur': 'مدت (ماہ)', 'type': 'number', 'default': '11', 'required': True},
            {'name': 'notice_period_days', 'label_en': 'Notice Period (Days)', 'label_ur': 'نوٹس کی مدت (دن)', 'type': 'number', 'default': '30', 'required': True},
            {'name': 'utility_bills_responsibility', 'label_en': 'Utility Bills Borne By', 'label_ur': 'یوٹیلٹی بلز کی ذمہ داری', 'type': 'text', 'default': 'Tenant / کرایہ دار'},
            {'name': 'special_conditions', 'label_en': 'Special Agreed Terms', 'label_ur': 'خصوصی شرائط و ضوابط', 'type': 'textarea'}
        ]
    },
    'employment_contract': {
        'name_en': 'Employment Contract',
        'name_ur': 'ملازمت کا معاہدہ',
        'category': 'Employment & Labor',
        'fields': [
            {'name': 'employer_name', 'label_en': 'Employer / Company Name', 'label_ur': 'کمپنی / آجر کا نام', 'type': 'text', 'required': True},
            {'name': 'employer_address', 'label_en': 'Employer Address', 'label_ur': 'آجر کا پتہ', 'type': 'textarea', 'required': True},
            {'name': 'employee_name', 'label_en': 'Employee Full Name', 'label_ur': 'ملازم کا مکمل نام', 'type': 'text', 'required': True},
            {'name': 'employee_cnic', 'label_en': 'Employee CNIC', 'label_ur': 'ملازم کا شناختی کارڈ نمبر', 'type': 'text', 'required': True},
            {'name': 'job_title', 'label_en': 'Job Title / Designation', 'label_ur': 'عہدہ / جاب ٹائٹل', 'type': 'text', 'required': True},
            {'name': 'monthly_salary', 'label_en': 'Monthly Salary (PKR)', 'label_ur': 'ماہانہ تنخواہ (روپے)', 'type': 'number', 'required': True},
            {'name': 'start_date', 'label_en': 'Joining Date', 'label_ur': 'شمولیت کی تاریخ', 'type': 'date', 'required': True},
            {'name': 'probation_months', 'label_en': 'Probation Period (Months)', 'label_ur': 'پروبیشن مدت (ماہ)', 'type': 'number', 'default': '3'},
            {'name': 'working_hours', 'label_en': 'Working Hours & Schedule', 'label_ur': 'اوقات کار', 'type': 'text', 'default': '9:00 AM to 5:00 PM (Monday - Friday)'},
            {'name': 'leave_entitlement', 'label_en': 'Annual Leaves (Days)', 'label_ur': 'سالانہ رخصتیں (دن)', 'type': 'number', 'default': '14'},
            {'name': 'termination_notice_days', 'label_en': 'Termination Notice (Days)', 'label_ur': 'خاتمہ ملازمت نوٹس (دن)', 'type': 'number', 'default': '30'}
        ]
    },
    'nda': {
        'name_en': 'Non-Disclosure Agreement (NDA)',
        'name_ur': 'معاہدہ راز داری',
        'category': 'Commercial Contracts',
        'fields': [
            {'name': 'disclosing_party', 'label_en': 'Disclosing Party Name', 'label_ur': 'راز افشاء کرنے والا فریق', 'type': 'text', 'required': True},
            {'name': 'receiving_party', 'label_en': 'Receiving Party Name', 'label_ur': 'معلومات وصول کرنے والا فریق', 'type': 'text', 'required': True},
            {'name': 'purpose', 'label_en': 'Purpose of Disclosure', 'label_ur': 'معلومات کی فراہمی کا مقصد', 'type': 'textarea', 'required': True},
            {'name': 'confidential_scope', 'label_en': 'Scope of Confidential Info', 'label_ur': 'خفیہ معلومات کا دائرہ کار', 'type': 'textarea'},
            {'name': 'duration_years', 'label_en': 'Confidentiality Duration (Years)', 'label_ur': 'مدتِ راز داری (سال)', 'type': 'number', 'default': '2'},
            {'name': 'governing_jurisdiction', 'label_en': 'Governing Province / City', 'label_ur': 'قانونی دائرہ اختیار / شہر', 'type': 'text', 'default': 'Lahore, Punjab, Pakistan'}
        ]
    },
    'partnership_agreement': {
        'name_en': 'Partnership Agreement',
        'name_ur': 'شراکت داری معاہدہ (پارٹنرشپ ڈیڈ)',
        'category': 'Commercial Contracts',
        'fields': [
            {'name': 'firm_name', 'label_en': 'Firm / Business Name', 'label_ur': 'فرم / کاروبار کا نام', 'type': 'text', 'required': True},
            {'name': 'principal_office', 'label_en': 'Principal Place of Business', 'label_ur': 'مرکزی دفتری پتہ', 'type': 'textarea', 'required': True},
            {'name': 'partner_1_name', 'label_en': 'Partner 1 Name & CNIC', 'label_ur': 'پہلے شراکت دار کا نام و شناختی کارڈ', 'type': 'text', 'required': True},
            {'name': 'partner_2_name', 'label_en': 'Partner 2 Name & CNIC', 'label_ur': 'دوسرے شراکت دار کا نام و شناختی کارڈ', 'type': 'text', 'required': True},
            {'name': 'profit_share_ratio', 'label_en': 'Profit & Loss Ratio (e.g. 50:50)', 'label_ur': 'نفع و نقصان کا تناسب', 'type': 'text', 'default': '50:50', 'required': True},
            {'name': 'capital_contribution', 'label_en': 'Capital Investment (PKR)', 'label_ur': 'سرمایہ کاری (روپے)', 'type': 'text', 'required': True},
            {'name': 'bank_operation', 'label_en': 'Bank Account Operation', 'label_ur': 'بینک اکاؤنٹ چلانے کا اختیار', 'type': 'text', 'default': 'Jointly by both Partners'}
        ]
    },
    'service_agreement': {
        'name_en': 'Service Agreement',
        'name_ur': 'معاہدہ فراہمی خدمات',
        'category': 'Commercial Contracts',
        'fields': [
            {'name': 'client_name', 'label_en': 'Client Name / Company', 'label_ur': 'کلائنٹ کا نام', 'type': 'text', 'required': True},
            {'name': 'service_provider', 'label_en': 'Service Provider Name', 'label_ur': 'خدمات فراہم کنندہ کا نام', 'type': 'text', 'required': True},
            {'name': 'services_description', 'label_en': 'Detailed Scope of Services', 'label_ur': 'خدمات کی تفصیلی تفصیل', 'type': 'textarea', 'required': True},
            {'name': 'service_fee', 'label_en': 'Service Fee / Compensation (PKR)', 'label_ur': 'معاوضہ (روپے)', 'type': 'number', 'required': True},
            {'name': 'delivery_timeline', 'label_en': 'Completion Timeline', 'label_ur': 'تکمیل کی مدت', 'type': 'text', 'required': True},
            {'name': 'payment_terms', 'label_en': 'Payment Terms & Milestones', 'label_ur': 'ادائیگی کے مراحل', 'type': 'textarea', 'default': '50% advance, 50% on final delivery.'}
        ]
    },
    'freelance_agreement': {
        'name_en': 'Freelance Work Agreement',
        'name_ur': 'فری لانس ورک معاہدہ',
        'category': 'Digital & Commercial',
        'fields': [
            {'name': 'client_name', 'label_en': 'Client / Buyer Name', 'label_ur': 'کلائنٹ / خریدار کا نام', 'type': 'text', 'required': True},
            {'name': 'freelancer_name', 'label_en': 'Freelancer Full Name', 'label_ur': 'فری لانسر کا مکمل نام', 'type': 'text', 'required': True},
            {'name': 'freelancer_cnic', 'label_en': 'Freelancer CNIC', 'label_ur': 'فری لانسر شناختی کارڈ', 'type': 'text', 'required': True},
            {'name': 'deliverables', 'label_en': 'Project Deliverables', 'label_ur': 'پروجیکٹ ڈیلیوری ایبلز', 'type': 'textarea', 'required': True},
            {'name': 'total_compensation', 'label_en': 'Total Remuneration (PKR or USD)', 'label_ur': 'کل معاوضہ', 'type': 'text', 'required': True},
            {'name': 'revisions_included', 'label_en': 'Revisions Included', 'label_ur': 'شامل ترامیم کی تعداد', 'type': 'number', 'default': '2'},
            {'name': 'ip_ownership', 'label_en': 'IP Rights Transfer Upon', 'label_ur': 'کاپی رائٹ کی منتقلی کی شرط', 'type': 'text', 'default': 'Full and final payment'}
        ]
    },
    'loan_agreement': {
        'name_en': 'Personal / Business Loan Agreement',
        'name_ur': 'معاہدہ قرضہ و ادھار',
        'category': 'Financial & Commercial',
        'fields': [
            {'name': 'lender_name', 'label_en': 'Lender Name', 'label_ur': 'قرض خواہ کا نام', 'type': 'text', 'required': True},
            {'name': 'lender_cnic', 'label_en': 'Lender CNIC', 'label_ur': 'قرض خواہ کا شناختی کارڈ', 'type': 'text', 'required': True},
            {'name': 'borrower_name', 'label_en': 'Borrower Name', 'label_ur': 'مقروض / قرض دار کا نام', 'type': 'text', 'required': True},
            {'name': 'borrower_cnic', 'label_en': 'Borrower CNIC', 'label_ur': 'قرض دار کا شناختی کارڈ', 'type': 'text', 'required': True},
            {'name': 'loan_amount', 'label_en': 'Loan Principal Amount (PKR)', 'label_ur': 'اصل رقم قرضہ (روپے)', 'type': 'number', 'required': True},
            {'name': 'disbursement_date', 'label_en': 'Disbursement Date', 'label_ur': 'ادائیگی قرض کی تاریخ', 'type': 'date', 'required': True},
            {'name': 'repayment_due_date', 'label_en': 'Repayment Due Date', 'label_ur': 'واپسی کی آخری تاریخ', 'type': 'date', 'required': True},
            {'name': 'repayment_mode', 'label_en': 'Repayment Mode (Lump sum / Monthly)', 'label_ur': 'واپسی کا طریقہ کار', 'type': 'text', 'default': 'Monthly installments or full sum on due date'}
        ]
    },
    'sale_agreement': {
        'name_en': 'Sale Agreement (Movable Property / Vehicle)',
        'name_ur': 'معاہدہ بیع (گاڑی / منقولہ جائیداد)',
        'category': 'Property & Sales',
        'fields': [
            {'name': 'seller_name', 'label_en': 'Seller Name & CNIC', 'label_ur': 'فروخت کنندہ کا نام و شناختی کارڈ', 'type': 'text', 'required': True},
            {'name': 'buyer_name', 'label_en': 'Buyer Name & CNIC', 'label_ur': 'خریدار کا نام و شناختی کارڈ', 'type': 'text', 'required': True},
            {'name': 'item_description', 'label_en': 'Item / Vehicle Details (Make, Model, Reg #)', 'label_ur': 'سامان / گاڑی کی تفصیل و رجسٹریشن نمبر', 'type': 'textarea', 'required': True},
            {'name': 'agreed_price', 'label_en': 'Total Sale Price (PKR)', 'label_ur': 'کل طے شدہ قیمت (روپے)', 'type': 'number', 'required': True},
            {'name': 'advance_paid', 'label_en': 'Advance / Token Paid (PKR)', 'label_ur': 'بیعانہ / ایڈوانس رقم', 'type': 'number', 'default': '0'},
            {'name': 'handover_date', 'label_en': 'Physical Handover Date', 'label_ur': 'قبضہ دینے کی تاریخ', 'type': 'date', 'required': True}
        ]
    },
    'legal_notice': {
        'name_en': 'Formal Legal Notice Draft',
        'name_ur': 'قانونی نوٹس مسودہ',
        'category': 'Notices & Demands',
        'fields': [
            {'name': 'sender_name', 'label_en': 'Sender / Aggrieved Party Name', 'label_ur': 'نوٹس بھیجنے والے کا نام', 'type': 'text', 'required': True},
            {'name': 'sender_address', 'label_en': 'Sender Full Address', 'label_ur': 'بھیجنے والے کا مکمل پتہ', 'type': 'textarea', 'required': True},
            {'name': 'recipient_name', 'label_en': 'Recipient / Defaulting Party Name', 'label_ur': 'نوٹس موصول کنندہ کا نام', 'type': 'text', 'required': True},
            {'name': 'recipient_address', 'label_en': 'Recipient Address', 'label_ur': 'موصول کنندہ کا پتہ', 'type': 'textarea', 'required': True},
            {'name': 'grievance_facts', 'label_en': 'Factual Background of Grievance', 'label_ur': 'معاملے اور شکایت کے حقائق', 'type': 'textarea', 'required': True},
            {'name': 'remedy_demanded', 'label_en': 'Demand / Action Required', 'label_ur': 'مطلوبہ اقدام یا رقم کی واپسی', 'type': 'textarea', 'required': True},
            {'name': 'compliance_days', 'label_en': 'Time to Comply (Days)', 'label_ur': 'عمل درآمد کی مہلت (دن)', 'type': 'number', 'default': '14'}
        ]
    },
    'resignation_letter': {
        'name_en': 'Formal Resignation Letter',
        'name_ur': 'باقاعدہ استعفیٰ نامہ',
        'category': 'Employment & Labor',
        'fields': [
            {'name': 'employee_name', 'label_en': 'Employee Name', 'label_ur': 'ملازم کا نام', 'type': 'text', 'required': True},
            {'name': 'employee_designation', 'label_en': 'Current Designation', 'label_ur': 'موجودہ عہدہ', 'type': 'text', 'required': True},
            {'name': 'manager_name', 'label_en': 'Reporting Manager / HR Head', 'label_ur': 'مینیجر یا ایچ آر کا نام', 'type': 'text', 'required': True},
            {'name': 'company_name', 'label_en': 'Company Name', 'label_ur': 'کمپنی کا نام', 'type': 'text', 'required': True},
            {'name': 'last_working_day', 'label_en': 'Intended Last Working Day', 'label_ur': 'آخری کام کرنے کا دن', 'type': 'date', 'required': True},
            {'name': 'reason', 'label_en': 'Reason for Resignation (Optional)', 'label_ur': 'استعفیٰ کی وجہ (اختیاری)', 'type': 'textarea', 'default': 'To pursue personal career growth'}
        ]
    },
    'affidavit': {
        'name_en': 'Affidavit Draft (Bayan-e-Halfi)',
        'name_ur': 'بیان حلفی مسودہ',
        'category': 'Formalities & Declarations',
        'fields': [
            {'name': 'deponent_name', 'label_en': 'Deponent Name (حلف اٹھانے والا)', 'label_ur': 'حلف کنندہ کا نام', 'type': 'text', 'required': True},
            {'name': 'father_name', 'label_en': "Father's / Husband's Name", 'label_ur': 'والد یا شوہر کا نام', 'type': 'text', 'required': True},
            {'name': 'cnic', 'label_en': 'Deponent CNIC', 'label_ur': 'شناختی کارڈ نمبر', 'type': 'text', 'required': True},
            {'name': 'address', 'label_en': 'Residential Address', 'label_ur': 'رہائشی پتہ', 'type': 'textarea', 'required': True},
            {'name': 'statement_points', 'label_en': 'Solemn Statements / Facts Sworn', 'label_ur': 'حقائق و بیانات جن کا حلف اٹھایا جا رہا ہے', 'type': 'textarea', 'required': True},
            {'name': 'purpose_authority', 'label_en': 'Authority / Office Submitted To', 'label_ur': 'جس ادارے میں جمع کرانا مقصود ہے', 'type': 'text', 'default': 'General / Relevant Authority'}
        ]
    },
    'authorization_letter': {
        'name_en': 'Authorization Letter / Authority Letter',
        'name_ur': 'اختیار نامہ / اجازت نامہ',
        'category': 'Formalities & Declarations',
        'fields': [
            {'name': 'principal_name', 'label_en': 'Authorizing Person (Principal)', 'label_ur': 'اختیار دینے والے کا نام', 'type': 'text', 'required': True},
            {'name': 'principal_cnic', 'label_en': 'Principal CNIC', 'label_ur': 'اختیار دینے والے کا شناختی کارڈ', 'type': 'text', 'required': True},
            {'name': 'authorized_person', 'label_en': 'Authorized Person (Agent)', 'label_ur': 'مجاز شخص کا نام', 'type': 'text', 'required': True},
            {'name': 'authorized_cnic', 'label_en': 'Authorized Person CNIC', 'label_ur': 'مجاز شخص کا شناختی کارڈ', 'type': 'text', 'required': True},
            {'name': 'delegated_powers', 'label_en': 'Specific Acts / Powers Authorized', 'label_ur': 'تفویض کردہ مخصوص اختیارات', 'type': 'textarea', 'required': True},
            {'name': 'valid_until', 'label_en': 'Validity Expiry Date', 'label_ur': 'آخری تاریخ معیاد', 'type': 'date', 'required': True}
        ]
    }
}


def compile_document_text(doc_type: str, data: Dict[str, Any], language: str = 'en') -> str:
    """Generate structured legal text draft from input parameters."""
    is_urdu = (language.lower() == 'ur')
    date_str = datetime.now().strftime('%d-%m-%Y')

    if doc_type == 'rental_agreement':
        if is_urdu:
            return f"""معاہدہ کرایہ داری (کرایہ نامہ)
تاریخ اجرا: {date_str}

فریق اول (مالک مکان):
جناب/محترمہ: {data.get('landlord_name', '__________')}
شناختی کارڈ نمبر: {data.get('landlord_cnic', '__________')}
(جسے بعد میں 'مالک مکان' کہا جائے گا)

فریق دوم (کرایہ دار):
جناب/محترمہ: {data.get('tenant_name', '__________')}
شناختی کارڈ نمبر: {data.get('tenant_cnic', '__________')}
(جسے بعد میں 'کرایہ دار' کہا جائے گا)

جائیداد کی تفصیل:
مکمل پتہ: {data.get('property_address', '__________')}

فریقین کے مابین باہمی رضامندی سے مندرجہ ذیل شرائط و ضوابط طے پائے ہیں:
۱. یہ کہ جائیداد مذکورہ کا ماہانہ کرایہ مبلغ {data.get('monthly_rent', '__________')} روپے مقرر کیا گیا ہے، جو کرایہ دار ہر ماہ کی ۱۰ تاریخ تک مالک مکان کو ادا کرنے کا پابند ہوگا۔
۲. یہ کہ کرایہ دار نے بطور سیکیورٹی ڈپازٹ (ضمانت) مبلغ {data.get('security_deposit', '__________')} روپے مالک مکان کو ادا کر دیے ہیں، جو کرایہ داری کے خاتمے پر بقایاجات منہا کر کے قابل واپسی ہوں گے۔
۳. یہ کہ معاہدہ ہذا کا آغاز مورخہ {data.get('start_date', date_str)} سے ہوگا اور اس کی کل مدت {data.get('duration_months', '11')} ماہ ہوگی۔
۴. یہ کہ یوٹیلٹی بلز (بجلی، گیس، پانی و صفائی) کی ذمہ داری بمطابق طے شدہ اصول ({data.get('utility_bills_responsibility', 'کرایہ دار')}) پر ہوگی۔
۵. یہ کہ کسی بھی فریق کی جانب سے معاہدہ وقت سے پہلے ختم کرنے کی صورت میں {data.get('notice_period_days', '30')} دن کا تحریری پیشگی نوٹس دینا لازمی ہوگا۔
۶. خصوصی شرائط: {data.get('special_conditions', 'کرایہ دار جائیداد میں بغیر پیشگی اجازت کوئی ساختمانی تبدیلی نہیں کرے گا۔')}

قانونی نوٹس و انتباہ:
یہ دستاویز ایک قانونی مسودہ ہے۔ متعلقہ صوبائی رینٹڈ پریمائزز ایکٹ کے تحت اس کا باقاعدہ اسٹامپ پیپر پر تحریر ہونا اور رینٹ رجسٹرار کے پاس اندراج قانونی تقاضا ہے۔

دستخط فریق اول (مالک مکان): ______________
دستخط فریق دوم (کرایہ دار): ______________

گواہ اول:
نام: ______________ شناختی کارڈ: ______________ دستخط: ______________
گواہ دوم:
نام: ______________ شناختی کارڈ: ______________ دستخط: ______________
"""
        else:
            return f"""TENANCY AGREEMENT (RENTAL CONTRACT)
Execution Date: {date_str}

BETWEEN:
Mr./Ms. {data.get('landlord_name', '__________')}
Holder of CNIC No. {data.get('landlord_cnic', '__________')}
(Hereinafter referred to as the "LANDLORD", which expression shall include legal heirs, successors, and assigns) of the ONE PART;

AND:
Mr./Ms. {data.get('tenant_name', '__________')}
Holder of CNIC No. {data.get('tenant_cnic', '__________')}
(Hereinafter referred to as the "TENANT", which expression shall include legal heirs, successors, and assigns) of the OTHER PART.

PREMISES:
The Landlord hereby demises to the Tenant the property located at:
{data.get('property_address', '__________')}

NOW THIS AGREEMENT WITNESSETH AND IT IS HEREBY MUTUALLY AGREED AS FOLLOWS:
1. RENT: The monthly rent for the demised premises shall be PKR {data.get('monthly_rent', '__________')}/- (Pakistani Rupees), payable in advance on or before the 10th day of each calendar month.
2. SECURITY DEPOSIT: The Tenant has paid a refundable security deposit of PKR {data.get('security_deposit', '__________')}/- to the Landlord. This sum shall be returned upon peaceful surrender of vacant possession, subject to deduction of unpaid utility bills or repair costs.
3. COMMENCEMENT & TERM: The tenancy commences on {data.get('start_date', date_str)} for a fixed term of {data.get('duration_months', '11')} months.
4. UTILITIES: All regular consumption charges (electricity, gas, water, sanitation) shall be paid punctually by: {data.get('utility_bills_responsibility', 'Tenant')}.
5. TERMINATION: Either party may terminate this tenancy prior to expiry by serving a minimum of {data.get('notice_period_days', '30')} days' written notice.
6. SPECIAL CONDITIONS: {data.get('special_conditions', 'The Tenant shall not sublet or make structural alterations without prior written consent.')}
7. GOVERNING LAW: This agreement shall be governed by and construed in accordance with the applicable Provincial Rented Premises legislation of Pakistan.

LEGAL NOTICE & FORMALITY REQUIREMENT:
This document is a draft prepared for mutual review. Under Pakistani law, tenancy agreements must be drawn on non-judicial stamp paper of requisite denomination and registered with the local Rent Registrar.

IN WITNESS WHEREOF, the parties hereto have subscribed their names on the date first written above.

___________________________                      ___________________________
LANDLORD SIGNATURE                               TENANT SIGNATURE

WITNESS 1:                                       WITNESS 2:
Name: _____________________                      Name: _____________________
CNIC: _____________________                      CNIC: _____________________
Signature: ________________                      Signature: ________________
"""

    elif doc_type == 'employment_contract':
        if is_urdu:
            return f"""معاہدہ ملازمت (ایمپلائمنٹ کنٹریکٹ)
تاریخ: {date_str}

کمپنی / آجر: {data.get('employer_name', '__________')}
پتہ: {data.get('employer_address', '__________')}

ملازم: جناب/محترمہ {data.get('employee_name', '__________')}
شناختی کارڈ نمبر: {data.get('employee_cnic', '__________')}

شرائط ملازمت:
۱. عہدہ: ملازم کو بطور '{data.get('job_title', '__________')}' خدمات انجام دینے کے لیے تعینات کیا جاتا ہے۔
۲. تاریخ شمولیت: ملازم {data.get('start_date', date_str)} سے اپنی ذمہ داریاں سنبھالے گا۔
۳. مشاہداتی مدت (پروبیشن): ملازمت کا ابتدائی مشاہداتی دور {data.get('probation_months', '3')} ماہ پر مشتمل ہوگا۔
۴. معاوضہ و تنخواہ: کمپنی ملازم کو ماہانہ تنخواہ مبلغ {data.get('monthly_salary', '__________')} روپے ادا کرے گی۔
۵. اوقات کار: معمول کے اوقات کار بمطابق ضابطہ {data.get('working_hours', '9:00 AM to 5:00 PM')} ہوں گے۔
۶. رخصتیں: ملازم کو سالانہ {data.get('leave_entitlement', '14')} ایام کی باقاعدہ با معاوضہ چھٹیوں کا حق ہوگا۔
۷. خاتمہ ملازمت: دونوں فریقین ملازمت کے اختتام کے لیے {data.get('termination_notice_days', '30')} دن کا تحریری نوٹس یا اس کے مساوی تنخواہ ادا کرنے کے پابند ہوں گے۔
۸. راز داری: ملازم کمپنی کی تمام خفیہ و دفتری معلومات کو مکمل طور پر راز میں رکھنے کا پابند ہوگا۔

دستخط برائے آجر / کمپنی: ____________________
دستخط ملازم: ____________________
"""
        else:
            return f"""EMPLOYMENT CONTRACT
Execution Date: {date_str}

BETWEEN:
{data.get('employer_name', '__________')}, having its registered office at:
{data.get('employer_address', '__________')} (hereinafter called the "EMPLOYER");

AND:
Mr./Ms. {data.get('employee_name', '__________')}, holder of CNIC No. {data.get('employee_cnic', '__________')} (hereinafter called the "EMPLOYEE").

TERMS AND CONDITIONS OF EMPLOYMENT:
1. APPOINTMENT: The Employer hereby appoints the Employee to the position of {data.get('job_title', '__________')}, effective from {data.get('start_date', date_str)}.
2. PROBATION: The Employee shall serve a probation period of {data.get('probation_months', '3')} months.
3. REMUNERATION: The Employer shall pay the Employee a monthly gross salary of PKR {data.get('monthly_salary', '__________')}/- subject to statutory tax deductions.
4. WORKING HOURS: Working hours shall be {data.get('working_hours', '40 hours per week')}.
5. LEAVE ENTITLEMENT: The Employee is entitled to {data.get('leave_entitlement', '14')} days of annual paid leave in accordance with Pakistani labor regulations.
6. TERMINATION: Post-confirmation, either party may terminate this employment by giving {data.get('termination_notice_days', '30')} days' written notice or pay in lieu thereof.
7. CONFIDENTIALITY: The Employee covenants to maintain strict confidentiality of all proprietary and commercial information of the Employer.
8. GOVERNING LAW: This contract is subject to the Industrial and Commercial Employment (Standing Orders) Ordinance 1968 and applicable Pakistani labor enactments.

SIGNED BY:

___________________________                      ___________________________
FOR AND ON BEHALF OF EMPLOYER                    EMPLOYEE SIGNATURE
"""

    elif doc_type == 'nda':
        if is_urdu:
            return f"""معاہدہ راز داری (نان ڈسکلوژر ایگریمنٹ)
تاریخ: {date_str}

فریق اول: {data.get('disclosing_party', '__________')}
فریق دوم: {data.get('receiving_party', '__________')}

مقصد: {data.get('purpose', 'تجارتی و تکنیکی شراکت داری کے امکانات کا جائزہ')}
خفیہ معلومات کا دائرہ: {data.get('confidential_scope', 'تمام تکنیکی، مالیاتی، کسٹمر ڈیٹا اور بزنس راز')}
مدتِ راز داری: {data.get('duration_years', '2')} سال
قانونی دائرہ اختیار: {data.get('governing_jurisdiction', 'عدالت ہائے پاکستان')}

شرائط:
۱. فریق دوم وعدہ کرتا ہے کہ وہ فریق اول کی فراہم کردہ خفیہ معلومات کا تحفظ کرے گا اور بغیر اجازت کسی تیسرے فریق پر افشاء نہیں کرے گا۔
۲. معلومات صرف مذکورہ بالا مقصد کے لیے استعمال کی جائیں گی۔
۳. معاہدے کی خلاف ورزی پر ہرجانے اور قانونی چارہ جوئی کا حق حاصل ہوگا۔

دستخط فریق اول: ____________________
دستخط فریق دوم: ____________________
"""
        else:
            return f"""MUTUAL NON-DISCLOSURE AGREEMENT (NDA)
Effective Date: {date_str}

PARTIES:
1. Disclosing Party: {data.get('disclosing_party', '__________')}
2. Receiving Party: {data.get('receiving_party', '__________')}

1. PURPOSE: The parties wish to explore a business relationship regarding:
{data.get('purpose', '__________')}

2. CONFIDENTIAL INFORMATION: Includes all non-public technical, commercial, financial, and intellectual property disclosed directly or indirectly. Scope: {data.get('confidential_scope', 'All proprietary materials.')}

3. OBLIGATIONS: The Receiving Party agrees to hold all Confidential Information in strict confidence and prevent unauthorized dissemination.

4. DURATION: These obligations shall remain in force for a period of {data.get('duration_years', '2')} years from the Effective Date.

5. GOVERNING LAW & JURISDICTION: This Agreement shall be governed by the laws of Pakistan, and the courts in {data.get('governing_jurisdiction', 'Pakistan')} shall have exclusive jurisdiction.

SIGNED:
___________________________                      ___________________________
DISCLOSING PARTY                                 RECEIVING PARTY
"""

    elif doc_type == 'affidavit':
        if is_urdu:
            return f"""بیان حلفی (حلف نامہ)
روبرو: اوتھ کمشنر / مجاز افسر

میں کہ مسمی/مسماۃ: {data.get('deponent_name', '__________')}
ولدیت / زوجیت: {data.get('father_name', '__________')}
شناختی کارڈ نمبر: {data.get('cnic', '__________')}
ساکن: {data.get('address', '__________')}

حلفیہ اقرار و بیان کرتا / کرتی ہوں کہ:
{data.get('statement_points', '۱. یہ کہ من مظہر تمام بیانات سچائی اور دیانتداری سے پیش کر رہا ہے۔\n۲. یہ کہ بیان ہذا میں کوئی بات مخفی نہ رکھی گئی ہے۔')}

یہ کہ یہ بیان حلفی بمقصد پیشکش برائے {data.get('purpose_authority', 'متعلقہ مجاز ادارہ')} تحریر کیا گیا ہے۔

تصدیق:
میں بحلف اقرار کرتا/کرتی ہوں کہ میرا یہ بیان حلفی میرے علم و یقین کے مطابق بالکل درست ہے اور اس میں کوئی امر خلافِ واقعہ نہیں۔

مورخہ: {date_str}
دستخط حلف کنندہ: ____________________
نشان انگوٹھا: ____________________
"""
        else:
            return f"""AFFIDAVIT
BEFORE THE OATH COMMISSIONER / NOTARY PUBLIC

I, {data.get('deponent_name', '__________')},
Son / Daughter / Wife of {data.get('father_name', '__________')},
Holder of CNIC No. {data.get('cnic', '__________')},
Resident of {data.get('address', '__________')},

DO HEREBY SOLEMNLY AFFIRM AND DECLARE ON OATH AS UNDER:
{data.get('statement_points', '1. That the statements made herein are true and correct to the best of my knowledge and belief.\n2. That nothing material has been concealed therein.')}

This Affidavit is executed for submission to: {data.get('purpose_authority', 'the concerned competent authority')}.

VERIFICATION:
Verified on oath at ________ on this {date_str} that the contents of above affidavit are true and correct, and nothing material has been concealed.

___________________________
DEPONENT SIGNATURE & THUMB IMPRESSION
"""

    elif doc_type == 'legal_notice':
        if is_urdu:
            return f"""قانونی نوٹس (رجسٹرڈ اے ڈی / بذریعہ کوریئر)
تاریخ: {date_str}

بخدمت: {data.get('recipient_name', '__________')}
پتہ: {data.get('recipient_address', '__________')}

منجانب: {data.get('sender_name', '__________')}
پتہ: {data.get('sender_address', '__________')}

جناب عالی!
یہ نوٹس آپ کو مطلع کرنے کے لیے جاری کیا جاتا ہے کہ:
حقائق:
{data.get('grievance_facts', 'آپ کی جانب سے واجب الادا ذمہ داریاں پوری نہیں کی گئیں جس سے شدید نقصان پہنچا ہے۔')}

مطالبہ:
{data.get('remedy_demanded', 'آپ فوری طور پر واجب الادا رقم یا ذمہ داری پوری کریں۔')}

آپ کو ہدایت کی جاتی ہے کہ اس نوٹس کی وصولی کے اندرون {data.get('compliance_days', '14')} یوم مذکورہ مطالبہ پورا کریں، بصورت دیگر آپ کے خلاف مجاز عدالت میں قانونی چارہ جوئی کی جائے گی جس کے تمام تر اخراجات و ہرجانہ کی ذمہ داری آپ پر عائد ہوگی۔

نوٹس دہندہ:
{data.get('sender_name', '__________')}
دستخط: ____________________
"""
        else:
            return f"""LEGAL NOTICE (REGISTERED AD / COURIER)
Date: {date_str}

TO:
{data.get('recipient_name', '__________')}
{data.get('recipient_address', '__________')}

FROM:
{data.get('sender_name', '__________')}
{data.get('sender_address', '__________')}

SUBJECT: FORMAL LEGAL NOTICE OF DEMAND

Sir/Madam,
Under instructions and on behalf of my client / the sender, you are hereby served with this formal legal notice:

FACTUAL BACKGROUND:
{data.get('grievance_facts', 'You have defaulted on your agreed legal obligations despite repeated requests.')}

DEMAND & REMEDY:
{data.get('remedy_demanded', 'You are hereby called upon to satisfy the outstanding obligation immediately.')}

NOTICE PERIOD:
You are hereby granted a period of {data.get('compliance_days', '14')} days from the receipt hereof to comply with the above demands. In the event of non-compliance, appropriate legal proceedings (civil and/or criminal) shall be instituted against you before competent Pakistani courts entirely at your risk and cost.

SENDER:
{data.get('sender_name', '__________')}
Signature: ____________________
"""

    elif doc_type == 'resignation_letter':
        if is_urdu:
            return f"""باقاعدہ استعفیٰ نامہ
تاریخ: {date_str}

بخدمت جناب: {data.get('manager_name', 'مینیجر صاحب')}
کمپنی: {data.get('company_name', '__________')}

عنوان: استعفیٰ برائے عہدہ {data.get('employee_designation', '__________')}

جناب عالی!
میں انتہائی شائستگی سے گزارش کرتا/کرتی ہوں کہ میں ذاتی وجوہات ({data.get('reason', 'کیریئر کی ترقی')}) کی بنا پر اپنے موجودہ عہدے سے مستعفی ہو رہا/رہی ہوں۔ میری ملازمت کا آخری دن {data.get('last_working_day', 'آئندہ نوٹس مدت کے بعد')} ہوگا۔

میں کمپنی میں اپنے دورِ ملازمت کے دوران ملنے والے تعاون اور مواقع کے لیے تہہ دل سے شکر گزار ہوں۔ میں اپنی تمام دفتری ذمہ داریاں اور ہینڈ اوور احسن طریقے سے مکمل کروں گا۔

نیازمند:
{data.get('employee_name', '__________')}
عہدہ: {data.get('employee_designation', '__________')}
دستخط: ____________________
"""
        else:
            return f"""FORMAL RESIGNATION LETTER
Date: {date_str}

To:
{data.get('manager_name', 'HR Manager')}
{data.get('company_name', '__________')}

SUBJECT: RESIGNATION FROM THE POSITION OF {data.get('employee_designation', 'EMPLOYEE')}

Dear Sir/Madam,
Please accept this letter as formal notification that I am resigning from my position as {data.get('employee_designation', '__________')} at {data.get('company_name', '__________')}.

My last working day with the organization will be {data.get('last_working_day', 'in accordance with notice period')}.

Reason: {data.get('reason', 'To pursue new professional opportunities.')}

I wish to express my sincere appreciation for the opportunities provided during my tenure. I assure you of my complete cooperation in handing over all duties and pending projects smoothly.

Sincerely,

___________________________
{data.get('employee_name', '__________')}
{data.get('employee_designation', '__________')}
"""

    elif doc_type == 'loan_agreement':
        if is_urdu:
            return f"""معاہدہ قرضہ و ادھار (قرض نامہ)
تاریخ اجرا: {date_str}

قرض خواہ (فریق اول):
جناب: {data.get('lender_name', '__________')} | شناختی کارڈ: {data.get('lender_cnic', '__________')}

مقروض / قرض دار (فریق دوم):
جناب: {data.get('borrower_name', '__________')} | شناختی کارڈ: {data.get('borrower_cnic', '__________')}

شرائط و اقرار نامہ:
۱. اصل رقم قرضہ: فریق اول نے فریق دوم کو بمبلغ {data.get('loan_amount', '__________')} روپے بحساب قرض حسنہ / باہمی قرض ادا کیے ہیں۔
۲. ترسیل: قرض کی فراہمی بتاریخ {data.get('disbursement_date', date_str)} عمل میں لائی گئی۔
۳. واپسی کی تاریخ: فریق دوم اقرار کرتا ہے کہ وہ یہ رقم مورخہ {data.get('repayment_due_date', '__________')} تک مکمل واپس کرے گا۔
۴. طریقہ کار: {data.get('repayment_mode', 'مقررہ مدت پر یکمشت ادائیگی')}۔

دستخط قرض خواہ: ____________________
دستخط قرض دار: ____________________
گواہ ۱: ____________________ گواہ ۲: ____________________
"""
        else:
            return f"""LOAN AGREEMENT
Date: {date_str}

BETWEEN:
Lender: {data.get('lender_name', '__________')} (CNIC: {data.get('lender_cnic', '__________')})
AND
Borrower: {data.get('borrower_name', '__________')} (CNIC: {data.get('borrower_cnic', '__________')})

1. PRINCIPAL LOAN AMOUNT: The Lender agrees to lend to the Borrower the principal sum of PKR {data.get('loan_amount', '__________')}/-.
2. DISBURSEMENT DATE: Disbursed on {data.get('disbursement_date', date_str)}.
3. REPAYMENT: The Borrower unconditionally promises to repay the full sum on or before {data.get('repayment_due_date', '__________')}. Mode: {data.get('repayment_mode', 'Single lump-sum payment')}.
4. GOVERNING LAW: Governed by the Contract Act 1872 of Pakistan.

SIGNATURES:
___________________________                      ___________________________
LENDER                                           BORROWER

WITNESS 1: ________________                      WITNESS 2: ________________
"""

    elif doc_type == 'partnership_agreement':
        if is_urdu:
            return f"""شراکت داری معاہدہ (پارٹنرشپ ڈیڈ)
تاریخ: {date_str}

نام فرم: {data.get('firm_name', '__________')}
مرکزی دفتر: {data.get('principal_office', '__________')}

شراکت دار اول: {data.get('partner_1_name', '__________')}
شراکت دار دوم: {data.get('partner_2_name', '__________')}

شرائط شراکت:
۱. نفع و نقصان کا تناسب: {data.get('profit_share_ratio', '50:50')}
۲. ابتدائی سرمایہ: {data.get('capital_contribution', '__________')} روپے
۳. بینک اکاؤنٹ کا انتظام: {data.get('bank_operation', 'مشترکہ دستخطوں سے')}
۴. یہ فرم پارٹنرشپ ایکٹ 1932 کے تحت رجسٹرڈ کی جائے گی۔

دستخط شراکت دار ۱: ____________________
دستخط شراکت دار ۲: ____________________
"""
        else:
            return f"""PARTNERSHIP DEED
Date: {date_str}

FIRM NAME: {data.get('firm_name', '__________')}
PRINCIPAL OFFICE: {data.get('principal_office', '__________')}

PARTNERS:
1. {data.get('partner_1_name', '__________')}
2. {data.get('partner_2_name', '__________')}

1. PROFIT & LOSS SHARING: In the ratio of {data.get('profit_share_ratio', '50:50')}.
2. CAPITAL: Total initial capital contribution of PKR {data.get('capital_contribution', '__________')}/-.
3. BANK ACCOUNT: Operated {data.get('bank_operation', 'Jointly by both partners')}.
4. REGISTRATION: The firm shall be duly registered under Section 58 of the Partnership Act 1932 with the Registrar of Firms.

PARTNER 1 SIGNATURE: ____________________        PARTNER 2 SIGNATURE: ____________________
"""

    elif doc_type == 'service_agreement':
        if is_urdu:
            return f"""معاہدہ فراہمی خدمات (سروس ایگریمنٹ)
تاریخ: {date_str}

کلائنٹ: {data.get('client_name', '__________')}
سروس فراہم کنندہ: {data.get('service_provider', '__________')}

خدمات کا دائرہ کار:
{data.get('services_description', '__________')}

معاوضہ: {data.get('service_fee', '__________')} روپے
تکمیل کی مدت: {data.get('delivery_timeline', '__________')}
ادائیگی کے مراحل: {data.get('payment_terms', 'طے شدہ سنگ میل کے مطابق')}

دستخط کلائنٹ: ____________________
دستخط سروس فراہم کنندہ: ____________________
"""
        else:
            return f"""SERVICE AGREEMENT
Date: {date_str}

CLIENT: {data.get('client_name', '__________')}
SERVICE PROVIDER: {data.get('service_provider', '__________')}

1. SCOPE OF SERVICES:
{data.get('services_description', '__________')}

2. COMPENSATION: Total service fee of PKR {data.get('service_fee', '__________')}/-.
3. TIMELINE: {data.get('delivery_timeline', '__________')}.
4. PAYMENT TERMS: {data.get('payment_terms', '50% upon signing, 50% upon successful completion.')}

CLIENT SIGNATURE: ____________________           PROVIDER SIGNATURE: ____________________
"""

    elif doc_type == 'freelance_agreement':
        if is_urdu:
            return f"""فری لانس ورک معاہدہ
تاریخ: {date_str}

کلائنٹ: {data.get('client_name', '__________')}
فری لانسر: {data.get('freelancer_name', '__________')} (شناختی کارڈ: {data.get('freelancer_cnic', '__________')})

منصوبہ و ڈیلیوری ایبلز:
{data.get('deliverables', '__________')}

کل معاوضہ: {data.get('total_compensation', '__________')}
شامل ترامیم: {data.get('revisions_included', '2')} مرتبہ
کاپی رائٹ کی منتقلی: {data.get('ip_ownership', 'مکمل حتمی ادائیگی پر')}

دستخط کلائنٹ: ____________________
دستخط فری لانسر: ____________________
"""
        else:
            return f"""FREELANCE WORK AGREEMENT
Date: {date_str}

CLIENT: {data.get('client_name', '__________')}
FREELANCER: {data.get('freelancer_name', '__________')} (CNIC: {data.get('freelancer_cnic', '__________')})

1. DELIVERABLES:
{data.get('deliverables', '__________')}

2. REMUNERATION: Total fee of {data.get('total_compensation', '__________')}.
3. REVISIONS: Includes {data.get('revisions_included', '2')} rounds of revisions.
4. INTELLECTUAL PROPERTY: Ownership transfers to Client upon {data.get('ip_ownership', 'full receipt of agreed payment')}.

CLIENT SIGNATURE: ____________________           FREELANCER SIGNATURE: ____________________
"""

    elif doc_type == 'sale_agreement':
        if is_urdu:
            return f"""معاہدہ بیع برائے منقولہ جائیداد / گاڑی
تاریخ: {date_str}

فروخت کنندہ: {data.get('seller_name', '__________')}
خریدار: {data.get('buyer_name', '__________')}

تفصیل گاڑی / سامان:
{data.get('item_description', '__________')}

کل قیمت فروخت: {data.get('agreed_price', '__________')} روپے
ادا شدہ ایڈوانس: {data.get('advance_paid', '0')} روپے
قبضہ حوالگی کی تاریخ: {data.get('handover_date', date_str)}

فروخت کنندہ اقرار کرتا ہے کہ مذکورہ سامان/گاڑی ہر قسم کے قانونی تنازعات اور ٹیکس واجبات سے پاک ہے۔

دستخط فروخت کنندہ: ____________________
دستخط خریدار: ____________________
"""
        else:
            return f"""SALE AGREEMENT (VEHICLE / MOVABLE PROPERTY)
Date: {date_str}

SELLER: {data.get('seller_name', '__________')}
BUYER: {data.get('buyer_name', '__________')}

1. DESCRIPTION OF ASSET/VEHICLE:
{data.get('item_description', '__________')}

2. TOTAL SALE PRICE: PKR {data.get('agreed_price', '__________')}/-.
3. ADVANCE PAID: PKR {data.get('advance_paid', '0')}/-.
4. DELIVERY OF POSSESSION: On {data.get('handover_date', date_str)}.
5. WARRANTY OF CLEAR TITLE: Seller warrants full, clear, and unencumbered ownership.

SELLER SIGNATURE: ____________________           BUYER SIGNATURE: ____________________
"""

    elif doc_type == 'authorization_letter':
        if is_urdu:
            return f"""اختیار نامہ / اتھارٹی لیٹر
تاریخ: {date_str}

منجانب (اصل مجاز کنندہ):
جناب: {data.get('principal_name', '__________')}
شناختی کارڈ نمبر: {data.get('principal_cnic', '__________')}

بنام مجاز نمائندہ:
جناب: {data.get('authorized_person', '__________')}
شناختی کارڈ نمبر: {data.get('authorized_cnic', '__________')}

تفویض کردہ اختیارات:
میں مذکورہ بالا شخص کو اپنی جانب سے مندرجہ ذیل امور سرانجام دینے کا مکمل مجاز بناتا/بناتی ہوں:
{data.get('delegated_powers', 'تمام متعلقہ دفاتر میں حاضری اور کاغذی کارروائی مکمل کرنا۔')}

یہ اختیار نامہ مورخہ {data.get('valid_until', '__________')} تک کارآمد رہے گا۔

دستخط اصل مجاز کنندہ: ____________________
دستخط مجاز نمائندہ: ____________________
"""
        else:
            return f"""LETTER OF AUTHORIZATION / AUTHORITY LETTER
Date: {date_str}

PRINCIPAL (Authorizing Party):
Name: {data.get('principal_name', '__________')}
CNIC: {data.get('principal_cnic', '__________')}

AUTHORIZED AGENT / REPRESENTATIVE:
Name: {data.get('authorized_person', '__________')}
CNIC: {data.get('authorized_cnic', '__________')}

DELEGATED POWERS:
The Principal hereby authorizes the Agent to act on their behalf in the following matters:
{data.get('delegated_powers', 'To appear, submit, represent, and sign relevant documentation.')}

VALIDITY: This authorization is valid until {data.get('valid_until', 'completion of specified matter')}.

PRINCIPAL SIGNATURE: ____________________        AGENT SIGNATURE: ____________________
"""

    # Generic fallback
    return f"LEGAL DRAFT: {doc_type}\nDate: {date_str}\n\n" + "\n".join([f"{k}: {v}" for k, v in data.items()])


def generate_docx(title: str, content: str, language: str = 'en') -> io.BytesIO:
    """Generate professional Word DOCX with headers, disclaimers, and formatting."""
    doc = DocxDocument()
    is_urdu = (language.lower() == 'ur')

    # Page Margins: 1 inch
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)

    # Header disclaimer banner
    p_header = doc.add_paragraph()
    p_header.alignment = WD_ALIGN_PARAGRAPH.RIGHT if is_urdu else WD_ALIGN_PARAGRAPH.LEFT
    run_disclaimer = p_header.add_run(
        "LEGALEASE PK - DRAFT LEGAL DOCUMENT (FOR REVIEW ONLY - VERIFY WITH ADVOCATE)"
        if not is_urdu else "لیگل ایز پاکستان - قانونی مسودہ (صرف جائزہ اور تصدیق کے لیے)"
    )
    run_disclaimer.font.size = Pt(8.5)
    run_disclaimer.font.color.rgb = RGBColor(140, 140, 140)
    run_disclaimer.italic = True

    # Document Title
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_title = p_title.add_run(title)
    run_title.font.size = Pt(16)
    run_title.bold = True
    run_title.font.color.rgb = RGBColor(15, 41, 66)  # Deep navy

    # Body Content
    lines = content.split('\n')
    for line in lines:
        stripped = line.strip()
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if is_urdu else WD_ALIGN_PARAGRAPH.LEFT

        if stripped.startswith(('BETWEEN:', 'PREMISES:', 'NOW THIS', 'TERMS', 'SUBJECT:', 'SIGNATURES:', 'فریق اول', 'فریق دوم', 'شرائط', 'قانونی نوٹس')):
            run = p.add_run(line)
            run.bold = True
            run.font.size = Pt(11)
            run.font.color.rgb = RGBColor(20, 35, 60)
        else:
            run = p.add_run(line)
            run.font.size = Pt(10.5)

    # Footer notice
    p_foot = doc.add_paragraph()
    p_foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_foot = p_foot.add_run(
        "\n--- Generated via LegalEase PK LegalTech Platform ---"
    )
    run_foot.font.size = Pt(8)
    run_foot.font.color.rgb = RGBColor(160, 160, 160)

    output = io.BytesIO()
    doc.save(output)
    output.seek(0)
    return output


def _register_pdf_fonts():
    """Register Unicode font for ReportLab PDF rendering."""
    # Check Windows font directory for Arial which has full Unicode Arabic/Urdu glyphs
    font_paths = [
        'C:/Windows/Fonts/arial.ttf',
        'C:/Windows/Fonts/tahoma.ttf',
        'C:/Windows/Fonts/segoeui.ttf'
    ]
    for fp in font_paths:
        if os.path.exists(fp):
            try:
                pdfmetrics.registerFont(TTFont('UnicodeFont', fp))
                return 'UnicodeFont'
            except Exception:
                pass
    return 'Helvetica'


def generate_pdf(title: str, content: str, language: str = 'en') -> io.BytesIO:
    """Generate professional PDF with ReportLab, supporting Urdu reshaping and RTL."""
    buffer = io.BytesIO()
    is_urdu = (language.lower() == 'ur')
    font_name = _register_pdf_fonts()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=45,
        leftMargin=45,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName=font_name,
        fontSize=15,
        leading=20,
        alignment=1 if not is_urdu else 1, # Center
        textColor=colors.HexColor('#0F2942')
    )

    disclaimer_style = ParagraphStyle(
        'DisclaimerBanner',
        parent=styles['Normal'],
        fontName=font_name,
        fontSize=8,
        leading=10,
        alignment=2 if is_urdu else 0,
        textColor=colors.HexColor('#718096')
    )

    body_style = ParagraphStyle(
        'DocBody',
        parent=styles['Normal'],
        fontName=font_name,
        fontSize=10,
        leading=14,
        alignment=2 if is_urdu else 0, # Right for Urdu, Left for English
        textColor=colors.HexColor('#1A202C')
    )

    bold_style = ParagraphStyle(
        'DocBold',
        parent=body_style,
        fontSize=10.5,
        leading=15,
        textColor=colors.HexColor('#0F2942')
    )

    story = []

    # Watermark / Draft Header
    header_text = "LEGALEASE PK - LEGAL DRAFT (FOR REVIEW ONLY - VERIFY WITH ADVOCATE)"
    if is_urdu:
        header_text = get_display(arabic_reshaper.reshape("لیگل ایز پاکستان - مسودہ (صرف جائزہ اور تصدیق کے لیے)"))
    story.append(Paragraph(header_text, disclaimer_style))
    story.append(Spacer(1, 10))

    # Title
    t_text = title
    if is_urdu:
        t_text = get_display(arabic_reshaper.reshape(title))
    story.append(Paragraph(t_text, title_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#CBD5E1'), spaceBefore=8, spaceAfter=15))

    # Content
    lines = content.split('\n')
    for line in lines:
        stripped = line.strip()
        if not stripped:
            story.append(Spacer(1, 6))
            continue

        if is_urdu:
            reshaped = arabic_reshaper.reshape(line)
            display_text = get_display(reshaped)
        else:
            display_text = line

        # Check for heading/bold lines
        if any(stripped.startswith(k) for k in ['BETWEEN:', 'PREMISES:', 'NOW THIS', 'TERMS', 'SUBJECT:', 'SIGNATURES:', 'فریق اول', 'فریق دوم', 'شرائط', 'قانونی نوٹس']):
            story.append(Paragraph(f"<b>{display_text}</b>", bold_style))
        else:
            story.append(Paragraph(display_text, body_style))
        story.append(Spacer(1, 3))

    story.append(Spacer(1, 15))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor('#E2E8F0'), spaceBefore=10, spaceAfter=8))
    
    footer_text = "Generated by LegalEase PK Platform | www.legalease.pk"
    if is_urdu:
        footer_text = get_display(arabic_reshaper.reshape("لیگل ایز پاکستان لیگل ٹیک پلیٹ فارم کے ذریعے تیار کردہ"))
    story.append(Paragraph(footer_text, disclaimer_style))

    doc.build(story)
    buffer.seek(0)
    return buffer
