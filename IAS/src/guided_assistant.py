"""Offline navigation and plain-language help fallback."""

def respond(question, results=None):
    q=question.lower()
    mapping=[(('how does ias work','how it works','what is ias'), 'How It Works', 'IAS guides you through downloading a template, uploading transactions, reviewing results, and downloading reports.'),
             (('upload','template','excel','csv','file'), 'Start Analysis', 'Open Start Analysis to download a template and upload your completed file. Only date, description and amount are required.'),
             (('remind','reminder','bill','due'), 'Reminders', 'Open Reminders to set a due date, time and recurrence. The pilot shows reminders when IAS is running.'),
             (('correction','correct','categor','flag','review'), 'Review & Corrections', 'Open Review & Corrections to inspect flagged entries and approve categories.'),
             (('report','download','export'), 'Reports', 'Open Reports to download your financial summary, transactions, review queue and data quality information.'),
             (('profile','name','timezone'), 'My Profile', 'Open My Profile to choose your preferred greeting name and time zone.'),
             (('dashboard','income','expense','cash flow','total','spend'), 'Dashboard', 'Open Dashboard to inspect calculated cash movement totals and categories. The dashboard needs a completed analysis.')]
    for words,page,msg in mapping:
        if any(w in q for w in words):return msg,{'type':'navigate','page':page}
    return 'I can guide you to an IAS feature. Ask how to upload, review transactions, view reports, or set reminders. For open-ended AI responses, configure an OpenAI API key locally.',None
