"""Privacy-preserving, deterministic answers to basic IAS dashboard questions.

Does not call a model, expose transactions, or modify any financial data.
"""
from __future__ import annotations


def local_financial_reply(question: str, results: dict | None, profile: str, currency_symbol: str = '$') -> str | None:
    """Return local summary if the question refers to the current analyzed finances.

    Return None for unrelated questions so the existing AI/guided workflow can handle them.
    """
    q = ' '.join(str(question).casefold().strip().split())
    summary_phrases = (
        'how are finances', 'how are my finances', 'how are the finances',
        'how are business finances', 'how are my business finances', 'how is my business doing',
        'how am i doing financially', 'how are we doing financially',
        'financial overview', 'financial summary', 'finances looking',
        'how is my cash flow', 'cash movement', 'cash flow',
        'what are my totals', 'show my totals', 'what is my net',
        'how much money', 'how much cash', 'my spending',
        'how are my expenses', 'give me a summary', 'summarize my finances',
    )
    upload_phrases = ('i uploaded it', 'i uploaded', 'already uploaded', 'i already sent', 'i analyzed it', 'already analyzed')
    is_summary = any(phrase in q for phrase in summary_phrases)
    is_upload = any(phrase in q for phrase in upload_phrases)
    if not (is_summary or is_upload):
        return None
    if not results or not isinstance(results.get('summary'), dict):
        return (f'I cannot see a completed analysis in your current {profile} workspace yet. '
                'If you uploaded a file, open Start Analysis and select Run Analysis; '
                'then return here. Personal and Business analyses are stored separately.')
    s = results['summary']
    def cash(key: str) -> str:
        return f"{currency_symbol}{float(s.get(key, 0)):,.2f}"
    accepted = int(s.get('valid', len(results.get('transactions', []))))
    review = len(results.get('review', []))
    invalid = int(s.get('invalid', 0))
    net = float(s.get('net', 0))
    movement = 'positive' if net > 0 else 'negative' if net < 0 else 'balanced'
    prefix = ('Yes—your file has been analyzed. ' if is_upload else '')
    return (
        f'{prefix}Your current {profile} workspace has **{accepted} accepted transactions**, '
        f'**{cash("inflows")} cash received** and **{cash("outflows")} cash paid**. '
        f'Your **net cash movement is {cash("net")} ({movement})**. '
        f'IAS marked **{review} transactions for review** and found **{invalid} invalid rows**. '
        'These are cash movements—not audited income, expenses, or profit. '
        'You can review the category chart and flagged items on your dashboard. '
        'This answer was calculated locally; no financial data was sent to OpenAI.'
    )
