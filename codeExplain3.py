# same code using the codeExplain but added conditional routing and Human approval 
import os
from openai import OpenAI
from dotenv import load_dotenv
from ddgs import DDGS
from typing import TypedDict
from langgraph.graph import StateGraph,END

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def ask_llm(prompt):
    response = client.chat.completions.create(
        model="gpt-4.1-mini",   # or gpt-5-mini if available to your account
        messages=[
            {"role": "system", "content": "You are a helpful AI teacher."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.3
    )

    return response.choices[0].message.content



# def calculator(expression):
#     try :
#         result = eval(expression)
#         return f"after calculate value is :  {result}"
#     except Exception as e :
#         return f"error : {e}"
        
# def simple_agent(user_input):
#     if "calculate" in user_input.lower():
#         expression = user_input.lower().replace("calculate","").strip()
#         result = calculator(expression)
#         return f"result of calculation is {result}"
#     else : 
#         return ask_llm(user_input)
        
# print(simple_agent("calculate 25*4"))
# print(simple_agent("explain what is langgraph one line calculate"))


def web_search(query,max_results=3): 
    result = []
    with DDGS() as ddgs :
        for r in ddgs.text(query,max_results=max_results):
            result.append({
                "title":r.get("title"),
                "href":r.get("href"),
                "body":r.get("body")
            })
    return result

# query = "any updates in cricket today ipl or international"

# serch_results = web_search(query)

# for item in serch_results:
#     print(item["title"])
#     print(item["body"])



def startup_researh_agent(idea):
    search_data = web_search(f"{idea} market trends competitors",max_results=5)
    
    context = "\n\n".join([
        f"Title : {item['title']}\n Summary : {item['body']}\n URL : {item['href']}"
        for item in search_data
    ])
    prompt = f"""
    you are a startup research analyst
    
    startup idea :
    {idea}
    
    web search data : 
    {context}
    
    give : 
    1 . market ooportunity
    2 . possiable competitors
    3 . target audience
    4 . Risks 
    5 . Final quick opinion
    """
    
    return ask_llm(prompt)
    
    
# state = {
#     "idea" : "AI tutor for telugu speaking students",
#     "research" : None,
#     "risk_management": None,
#     "final_report":None
# }

# state["research"] = startup_researh_agent(state["idea"])

# print(state["research"])


class StartupState(TypedDict):
    idea : str
    research : str 
    risks : str 
    approval : str
    # risk_level : str
    # improvement:str
    final_report : str

#  create node means create agent agent is nothing but function here

def research_node(state:StartupState):
    research = startup_researh_agent(state["idea"])
    return {"research":research}

# def risk_level_node(state:StartupState):
#     prompt = f"""
#     based on the risks below , classify risk level as only one word  :
    
#     LOW , MEDIUM , or HIGH
    
#     Risks : {state["risks"]}
     
#     """
#     risk_level = ask_llm(prompt).strip().upper()
#     return {"risk_level":risk_level}


def risk_node(state:StartupState):
    prompt = f"""
    analyze risks for this startup idea
    
    Idea : {state["idea"]}
    
    research : {state["research"]}
    
    give me top 5 risks with explination .
    
    """
    risks = ask_llm(prompt)
    return {"risks" :risks }

# def imrovement_node(state:StartupState):
#     prompt = f"""
#     the startup idea as high risk.
    
#     Idea : {state['idea']}
#     risks : {state["risks"]}
    
#     suggest improvemnts to reduce risks 
#     """
#     improvement =  ask_llm(prompt)
#     return  {"improvement":improvement}


# def route_by_risk(state:StartupState):
#     if "HIGH" in state["risk_level"]:
#         return "improvement"
#     return "final_report"
    
    

def  report_node(state:StartupState):
    prompt = f"""
    
    create final startup validation report
    
    idea : {state["idea"]}
    research : {state["research"]}
    risks : {state["risks"]}
    improvements : {state.get("improvement", "No improvements needed")}
    
    Format : 
    _ idea summary
    _ market opportunity
    _ Risks
    _recommendation
    _ score out of 10
    
    """
    final_report = ask_llm(prompt)
    return {"final_report" : final_report}


def human_approval_node(state):
    print("\n ====== HUMAN REVIEW =======")
    print("idea" ,  state["idea"])
    print("\n Risks \n ", state["risks"])
    approval = input("\n Do you approve final report generation ? yes/no : ")
    
    if approval.lower() == "yes" :
        return {"approval" : "approved"}
    else :
        return {"approval" : "rejected"}
    
def rejected_node(state):
    return {
        "final_report" :"Human rejected report genaration . plese improve the startup idea first."
    }
    
def approval_router(state:StartupState):
    if state["approval"] == "approved":
        return "final_report"
    return "rejected"


graph = StateGraph(StartupState)

# add nodes into graph

graph.add_node("research",research_node)
graph.add_node("risk_analysis",risk_node)
# graph.add_node("risk_level",risk_level_node)
# graph.add_node("improvement",imrovement_node)
graph.add_node("human_approval",human_approval_node)
graph.add_node("final_report",report_node)
graph.add_node("rejected",rejected_node)

# set entry point and connection nodes with the help of edge

graph.set_entry_point("research")
graph.add_edge("research","risk_analysis")
graph.add_edge("risk_analysis","human_approval")
# graph.add_conditional_edges(
#     "risk_level",
#     route_by_risk,
#     {
#         "improvement":"improvement",
#         "final_report":"final_report"
#     }
# )
# graph.add_edge("improvement","final_report")
graph.add_conditional_edges(
    "human_approval",
    approval_router,
    {
        "final_report" :"final_report",
        "rejected" : "rejected"
    }
)
graph.add_edge("final_report",END)
graph.add_edge("rejected" ,END)

app = graph.compile()

result  = app.invoke({
    "idea" : "AI tutor for Telugu speaking students "
})

print(result["final_report"])
    

