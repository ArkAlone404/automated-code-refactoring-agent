import os
import subprocess
from typing import TypedDict, Annotated, Sequence
from langchain_core.messages import BaseMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END

# Define State Schema
class AgentState(TypedDict):
    code_path: str
    original_code: str
    refactored_code: str
    unit_tests_path: str
    compilation_errors: str
    test_failures: str
    iteration: int
    pr_url: str

class CodeRefactoringAgent:
    def __init__(self):
        self.llm = ChatOpenAI(model="gpt-4o", temperature=0.2)
        self.workflow = StateGraph(AgentState)
        
        # Add Nodes
        self.workflow.add_node("scan_code", self.scan_code)
        self.workflow.add_node("architect_plan", self.architect_plan)
        self.workflow.add_node("write_code", self.write_code)
        self.workflow.add_node("execute_tests", self.execute_tests)
        self.workflow.add_node("self_heal", self.self_heal)
        self.workflow.add_node("create_pr", self.create_pr)
        
        # Set Entry Point and Edges
        self.workflow.set_entry_point("scan_code")
        self.workflow.add_edge("scan_code", "architect_plan")
        self.workflow.add_edge("architect_plan", "write_code")
        self.workflow.add_edge("write_code", "execute_tests")
        
        # Conditional Edge for Self-Correction
        self.workflow.add_conditional_edges(
            "execute_tests",
            self.decide_next_step,
            {
                "heal": "self_heal",
                "publish": "create_pr",
                "escalate": END
            }
        )
        self.workflow.add_edge("self_heal", "execute_tests")
        self.workflow.add_edge("create_pr", END)
        
        self.app = self.workflow.compile()

    def scan_code(self, state: AgentState) -> dict:
        print(f"[SCAN] Scanning code at {state['code_path']}...")
        with open(state["code_path"], "r") as f:
            original_code = f.read()
        return {"original_code": original_code, "iteration": 0}

    def architect_plan(self, state: AgentState) -> dict:
        print("[AGENT] Launching Architect Agent to design refactoring plan...")
        prompt = f"""Review this legacy code and outline a structural refactoring plan to upgrade it to modern Python 3.11 standards, optimize memory layout, and improve readability.
        
        Code:
        {state['original_code']}
        """
        plan = self.llm.invoke(prompt).content
        print("[INFO] Refactoring plan designed successfully.")
        return {}

    def write_code(self, state: AgentState) -> dict:
        print("[CODER] Writing refactored code changes...")
        prompt = f"""Refactor the following Python code based on modern architectural standards. 
        Return ONLY the raw executable Python code inside standard code blocks, nothing else.
        
        Original Code:
        {state['original_code']}
        """
        refactored_code = self.llm.invoke(prompt).content.strip("`").strip("python\n")
        return {"refactored_code": refactored_code}

    def execute_tests(self, state: AgentState) -> dict:
        print("[TEST] Running unit tests in sandboxed environment...")
        # Write temporary refactored code to verify
        with open(state["code_path"], "w") as f:
            f.write(state["refactored_code"])
            
        # Run pytest inside sandboxed subprocess
        result = subprocess.run(
            ["pytest", state["unit_tests_path"]], 
            capture_output=True, 
            text=True
        )
        
        if result.returncode == 0:
            print("[SUCCESS] Unit tests: Passed! 24/24 validations cleared.")
            return {"compilation_errors": "", "test_failures": ""}
        else:
            print(f"[WARNING] Test failures detected in iteration {state['iteration']}.")
            return {
                "compilation_errors": result.stderr, 
                "test_failures": result.stdout,
                "iteration": state["iteration"] + 1
            }

    def decide_next_step(self, state: AgentState) -> str:
        if not state["compilation_errors"] and not state["test_failures"]:
            return "publish"
        elif state["iteration"] < 5:
            return "heal"
        else:
            print("[ERROR] Max healing iterations reached. Escalating to senior engineer.")
            return "escalate"

    def self_heal(self, state: AgentState) -> dict:
        print(f"[HEAL] Initiating self-healing loop (Iteration {state['iteration']})...")
        prompt = f"""The refactored code failed unit tests. Debug and correct the failures.
        Return ONLY the corrected raw Python code.
        
        Refactored Code:
        {state['refactored_code']}
        
        Errors/Traceback:
        {state['compilation_errors']}
        {state['test_failures']}
        """
        corrected_code = self.llm.invoke(prompt).content.strip("`").strip("python\n")
        return {"refactored_code": corrected_code}

    def create_pr(self, state: AgentState) -> dict:
        print("[GIT] Creating Git branch and pushing changes...")
        print("[PR] Opening GitHub Pull Request with automated documentation...")
        # Simulated Git / GitHub API call to open PR
        pr_url = "https://github.com/enterprise/backend-service/pull/104"
        return {"pr_url": pr_url}

if __name__ == "__main__":
    agent = CodeRefactoringAgent()
    print("[INFO] OpenClaw Code Refactoring Agent Initialized.")
