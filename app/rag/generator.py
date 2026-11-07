from app.rag.retriever import MoinSystemsRetriever

def generate_prompt(user_query: str, retrieved_chunks: list[dict]) -> str:
    prompt = f"User Query: {user_query}\n\n"

    """
Generates a prompt for the LLM based on the user query and retrieved knowledge chunks.

Args:
    user_query (str): The user's input query.

    retrieved_chunks (list[dict]): A list of dictionaries containing retrieved knowledge chunks.

Returns:
    str: A formatted prompt string for the LLM.

"""
    
    if retrieved_chunks:
        prompt += "Relevant Knowledge Chunks:\n"
        seen_content = set() # Duplicate control
        counter = 1
        
        for chunk in retrieved_chunks:
            content = chunk['content']
            if content in seen_content:
                continue
            seen_content.add(content)
            
            prompt += f"{counter}. Title: {chunk['title']}\n"
            prompt += f"   Category: {chunk['category']}\n"
            prompt += f"   Content: {content}\n"
            prompt += f"   Similarity Score: {chunk['similarity_score']:.4f}\n\n"
            counter += 1
    else:
        prompt += "No relevant knowledge chunks were found.\n\n"
        
    prompt += "Please provide a comprehensive answer to the user's query based on the above knowledge chunks."
    return prompt