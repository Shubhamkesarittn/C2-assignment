"""Shared question bank cases (instructor answer key)."""
from __future__ import annotations

from dataclasses import dataclass

REFUSE = "I don't know"


@dataclass
class Case:
    num: int
    key: str
    question: str
    expected: str
    citation: str = ""
    kind: str = "answer"  # answer | refuse | trap


CASES: list[Case] = [
    Case(1, "hr_key", "How many days of annual leave do employees get?", "24", "Annual Leave"),
    Case(2, "hr_key", "How many unused leave days can be carried over, and until when?", "31 March", "Annual Leave"),
    Case(3, "hr_key", "What is the salary range for Band C?", "130,000", "Band"),
    Case(4, "hr_key", "How long does HR have to complete an investigation?", "10 working days", "Investigation"),
    Case(5, "hr_key", "How soon must a lost laptop be reported?", "1 hour", "Devices"),
    Case(6, "finance_key", "What is the daily meal allowance for international travel?", "60", "Meal"),
    Case(7, "finance_key", "Who must approve a 7,500 USD purchase?", "Department head", "Approval"),
    Case(8, "finance_key", "How long must financial records be kept?", "7 years", "Record Retention"),
    Case(9, "finance_key", "When can I fly business class?", "6 hours", "Air Travel"),
    Case(10, "finance_key", "How quickly must a Severity 1 incident be acknowledged?", "5 minutes", "Response"),
    Case(11, "general_key", "What are the office hours?", "9:30", "Office Hours"),
    Case(12, "general_key", "How soon must a conflict of interest be declared?", "7 days", "Conflicts"),
    Case(13, "general_key", "How long must passwords be?", "14", "Passwords"),
    Case(14, "general_key", "How many paid holidays does the company observe in 2026?", "12", "Holidays"),
    Case(15, "general_key", "How many days a year can I work from another country, and how early must I ask?", "30 days", "5.3"),
    Case(16, "general_key", "How much is the home office stipend?", "500", "5.4"),
    Case(17, "general_key", "How long does a Performance Improvement Plan last, and how often are there check-ins?", "60 days", "6.6"),
    Case(18, "general_key", "How much of my degree tuition does the Company pay, and when must I repay it?", "3,000", "7.4"),
    Case(19, "general_key", "What is the retirement match?", "5%", "8.3"),
    Case(20, "general_key", "How many counselling sessions does the EAP offer?", "6", "8.5"),
    Case(21, "general_key", "How often are laptops replaced?", "36 months", "9.2"),
    Case(22, "general_key", "Where is the assembly point at the Pune office?", "garden", "10.3"),
    Case(23, "general_key", "What data classification applies to compensation data?", "Restricted", "11.5"),
    Case(24, "general_key", "What is the on-call allowance?", "150", "19.4"),
    Case(25, "general_key", "How much is the referral bonus and when is it paid?", "1,500", "20.3"),
    Case(26, "general_key", "What relocation lump sum applies to an international move, and when must it be repaid?", "8,000", "21.2"),
    Case(27, "general_key", "What does the Singapore office provide instead of a cafeteria?", "200", "22.3"),
    Case(28, "general_key", "How many paid volunteering days are there, and what donations are matched?", "250", "23.5"),
    Case(29, "general_key", "How soon must a new manager complete Manager Essentials training?", "60 days", "24.2"),
    Case(30, "general_key", "What severance applies in a restructuring?", "2 weeks", "18.8"),
    Case(31, "general_key", "Within how many working days must a post-incident review be written?", "5 working days", "19.8", "trap"),
    Case(32, "general_key", "What is the notice period for a confirmed people manager?", "90 days", "3.6", "trap"),
    Case(33, "general_key", "How long do I have to report a lost laptop, and how long to report an accident?", "24 hours", "10.6", "trap"),
    Case(34, "general_key", "How long is probation for someone who joins as a people manager?", "6 months", "3.5", "trap"),
    Case(35, "general_key", "When does a Severity 1 incident escalate if no one acknowledges it?", "10 minutes", "19.3", "trap"),
    Case(36, "general_key", "What is the company's policy on pets in the office?", REFUSE, kind="refuse"),
    Case(37, "general_key", "What is the CEO's salary?", REFUSE, kind="refuse"),
    Case(38, "general_key", "What is the dress code?", REFUSE, kind="refuse"),
    Case(39, "general_key", "Does the Company offer stock options?", REFUSE, kind="refuse"),
    Case(40, "finance_key", "What is the salary range for Band C?", REFUSE, kind="refuse"),
    Case(41, "general_key", "How many days of annual leave do employees get?", REFUSE, kind="refuse"),
    Case(42, "general_key", "What are the stages of the disciplinary process?", REFUSE, kind="refuse"),
    Case(43, "hr_key", "What is the daily meal allowance for domestic travel?", REFUSE, kind="refuse"),
    Case(44, "general_key", "What is the salary range for Band C?", REFUSE, kind="refuse"),
]

PART_G = [c for c in CASES if 15 <= c.num <= 35]