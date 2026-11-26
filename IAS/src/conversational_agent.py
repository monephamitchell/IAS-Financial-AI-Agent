"""IAS text assistant. Calls the OpenAI Responses API, with read-only tools.
Never executes financial actions without the client's separate confirmation.
"""
from __future__ import annotations
import json
from decimal import Decimal
from assistant_safety import screen_assistant_request
from agent_orchestrator import run_goal, format_result, SUPPORTED_GOALS, get_verified_summary

PAGES = ['Home','Start Analysis','Dashboard','Budget Planner','Review & Corrections','Reports','Reminders','How It Works','My Profile','Categories & Settings']

TOOLS = [
 {"type":"function","name":"run_financial_workflow","description":"Execute an auditable, read-only multi-step financial workflow with real tools, total verification and proposed user actions. Best for analysis, review, report preparation, and budget comparisons. Never changes financial data or downloads a report without user action.","parameters":{"type":"object","properties":{"goal":{"type":"string","enum":list(SUPPORTED_GOALS)}} ,"required":["goal"],"additionalProperties":False}},
 {"type":"function","name":"navigate","description":"Offer a page navigation to the client. The UI will show an explicit button, not silently redirect.","parameters":{"type":"object","properties":{"page":{"type":"string","enum":PAGES}},"required":["page"],"additionalProperties":False}},
 {"type":"function","name":"get_financial_summary","description":"Read exact financial totals calculated by IAS; returns no data until a file is analyzed.","parameters":{"type":"object","properties":{},"additionalProperties":False}},
 {"type":"function","name":"get_spending_by_category","description":"Get totals for a requested category from processed transaction amounts. Negative amounts are cash outflows, not necessarily accounting expenses.","parameters":{"type":"object","properties":{"category":{"type":"string"}},"required":["category"],"additionalProperties":False}},
 {"type":"function","name":"get_review_count","description":"Retrieve the number of flagged items and summary of why IAS flagged them.","parameters":{"type":"object","properties":{},"additionalProperties":False}},
 {"type":"function","name":"propose_reminder","description":"Prepare a reminder for the client to review. Never save without confirmation.","parameters":{"type":"object","properties":{"title":{"type":"string"},"due_local":{"type":"string","description":"YYYY-MM-DD HH:MM in user time zone"},"repeat":{"type":"string","enum":["Once","Weekly","Monthly"]}},"required":["title","due_local","repeat"],"additionalProperties":False}},
 {"type":"function","name":"propose_correction","description":"Prepare a category correction for explicit client approval. Does not save it.","parameters":{"type":"object","properties":{"description":{"type":"string"},"category":{"type":"string"}},"required":["description","category"],"additionalProperties":False}},
]

INSTRUCTIONS = """You are IAS Assistant, the kind, clear, approachable assistant in Immaculate Automation Solutions' local financial automation pilot. Be concise, helpful and beginner-friendly. Answer how to use the app, offer relevant navigation via navigate, explain concepts, and use the read-only tools for actual totals. Never guess financial totals, individual transactions, dates, or whether a payment happened. Signed cash movements are NOT audited income/profit/expense figures. For reminder requests, ask for missing dates/times, use the user's time zone and call propose_reminder. Do not say it has been saved unless the app confirms. For transaction corrections, call propose_correction and wait for approval. Never promise payments, connect bank accounts, provide regulated financial advice, or claim the application is secure for real customer financial data. If no file has been analyzed, explain how to start. Acknowledge limitations politely. If user asks to navigate, including to Budget Planner, use the navigation tool. For multi-step analysis, financial report preparation, exception analysis or budget comparison, use run_financial_workflow and accurately describe its verified results. For building a budget, explain the Budget Planner flow and offer navigation; IAS only saves user-approved changes. Do not invent or modify budgets through chat.  You cannot proactively send messages if the app is not open. Prefer one or two short paragraphs."""

def _stringify(x):
    if isinstance(x,Decimal): return str(x)
    if isinstance(x,dict): return {k:_stringify(v) for k,v in x.items()}
    if isinstance(x,list): return [_stringify(v) for v in x]
    return x

def execute_tool(name,args,results,profile,categories,budget=None):
    if name=='run_financial_workflow':
        goal=args.get('goal','')
        if goal not in SUPPORTED_GOALS:return {'error':'Unsupported workflow'},None
        report=run_goal(goal,results,profile,budget)
        action=report['proposed_actions'][0] if report['proposed_actions'] else None
        return {'response':format_result(report),'audit':report['plan'],'verified':report['verified']},action
    if name=='navigate':
        page=args.get('page')
        if page not in PAGES: return {"error":"Unknown page"},None
        return {"navigation_offer":page}, {"type":"navigate","page":page}
    if name=='get_financial_summary':
        if not results: return {"message":"No uploaded analysis yet"},None
        try:return _stringify(get_verified_summary(results,profile)),None
        except ValueError as error:return {"error":str(error)},None
    if name=='get_spending_by_category':
        if not results:return {"message":"No uploaded analysis yet"},None
        category=args.get('category','')
        matches=[x for x in results['transactions'] if x['Category'].casefold()==category.casefold()]
        outflows=sum(-min(0,float(x['Amount'])) for x in matches)
        return {"category":category,"matched_rows":len(matches),"cash_outflows":round(outflows,2),"note":"Cash outflows, not necessarily expenses."},None
    if name=='get_review_count':
        if not results:return {"message":"No analysis yet"},None
        return {"count":len(results['review']),"reasons":[str(x['Review reason']) for x in results['review'][:8]]},None
    if name=='propose_reminder':
        title=str(args.get('title','')).strip(); due=str(args.get('due_local','')).strip(); repeat=args.get('repeat','Once')
        from datetime import datetime
        try:datetime.strptime(due,'%Y-%m-%d %H:%M')
        except ValueError:return {"error":"Use date and time YYYY-MM-DD HH:MM; ask the client for clarification."},None
        if not title or len(title)>140 or repeat not in ('Once','Weekly','Monthly'):return {"error":"Invalid reminder details"},None
        action={"type":"reminder","title":title,"due_local":due,"repeat":repeat}
        return {"status":"Pending client confirmation; not saved","details":action},action
    if name=='propose_correction':
        desc=str(args.get('description','')).strip();category=str(args.get('category','')).strip()
        if not desc or category not in categories:return {"error":"Unknown category or description. Ask user to select a valid category."},None
        action={"type":"correction","description":desc,"category":category,"profile":profile}
        return {"status":"Pending client confirmation; not saved","details":action},action
    return {"error":"Tool is not available"},None

def converse(api_key, model, chat, latest_question, results, profile, timezone, categories, budget=None):
    blocked=screen_assistant_request(latest_question)
    if blocked:
        return blocked, []
    from openai import OpenAI
    client=OpenAI(api_key=api_key,timeout=25.0,max_retries=1)
    context=f"Client workspace: {profile}. Client time zone: {timezone}. Allowed categories: {', '.join(categories)}. Financial analysis available: {bool(results)}. Current question must be handled with tools, not made-up figures."
    messages=[]
    for role,content in chat[-12:]:
        if role in ('user','assistant'): messages.append({"role":role,"content":str(content)[:1500]})
    messages.append({"role":"user","content":latest_question[:1600]})
    pending=[]
    response=client.responses.create(model=model,instructions=INSTRUCTIONS+'\n'+context,input=messages,tools=TOOLS,store=False,max_output_tokens=550)
    for _ in range(4):
        calls=[obj for obj in response.output if getattr(obj,'type',None)=='function_call']
        if not calls:
            return (response.output_text or 'I can help you find the right part of IAS.'),pending
        messages.extend([x.model_dump(exclude_none=True) for x in response.output])
        for call in calls:
            try:params=json.loads(call.arguments)
            except json.JSONDecodeError:params={}
            result,action=execute_tool(call.name,params,results,profile,categories,budget)
            if action:pending.append(action)
            messages.append({"type":"function_call_output","call_id":call.call_id,"output":json.dumps(result)})
        response=client.responses.create(model=model,instructions=INSTRUCTIONS+'\n'+context,input=messages,tools=TOOLS,store=False,max_output_tokens=550)
    return (response.output_text or 'I can help with one request at a time.'),pending
