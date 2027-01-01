from src.agents.graph_rag import build_rag_graph

if __name__ == "__main__":
    app = build_rag_graph()
    config = {"configurable": {"thread_id": "test-session-1"}}

    # Turn 1
    turn_1 = app.invoke(
        {"question": "What is the difference between verification and validation in NASA systems engineering?"},
        config=config,
    )
    print("\n--- Turn 1 Answer ---\n", turn_1["generation"])

    # Turn 2 (uses the same thread_id to recall Turn 1)
    turn_2 = app.invoke(
        {"question": "What are the four standard methods used for the first one?"},
        config=config,
    )
    print("\n--- Turn 2 Rewritten Query ---\n", turn_2["search_query"])
    print("\n--- Turn 2 Answer ---\n", turn_2["generation"])