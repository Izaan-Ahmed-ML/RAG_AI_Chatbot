export interface ChatSession {
  session_token: string;
  status: string;
}

const API_BASE_URL = "http://127.0.0.1:8000/api/v1";

//frontend connecting function to fast api 
export async function createChatSession(): Promise<ChatSession> {
  const response = await fetch(`${API_BASE_URL}/sessions/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
  });
  if (!response.ok) throw new Error("Failed to create session");
  return response.json();
}

export async function sendChatMessageStream(
  sessionToken: string,
  content: string,
  onChunk: (chunk: string) => void,
  onMetadata?: (data: { intent?: string; lead_state?: string }) => void
) {
  const response = await fetch(`${API_BASE_URL}/chat/messages/stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      session_token: sessionToken,
      message: content,
    }),
  });
  if (!response.ok) throw new Error("Failed to stream chat message");

  const reader = response.body?.getReader();
  if (!reader) return;
  console.log("Streaming started successfully for session:", sessionToken);
  console.log("Response body reader initialized:", reader);

  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    console.log("Received chunk:", value);

    // Decode incoming chunk and append to buffer
    buffer += decoder.decode(value, { stream: true });
    console.log("Buffer after decoding:", buffer);

    
    // Split by newline since the backend guarantees separate lines
    const lines = buffer.split("\n");
    console.log("Lines after splitting buffer:", lines);
    
    // // Retain any incomplete trailing fragment in the buffer
    buffer = lines.pop() || "";
    console.log("Buffer after popping last line:", buffer);
    console.log("Processing lines:", lines);


    for (const line of lines) {
    const trimmed = line.trim();
    if (trimmed.startsWith("data:")) {
        const jsonStr = trimmed.replace("data:", "").trim();
        if (jsonStr) {
        try {
            const data = JSON.parse(jsonStr);
            
            // Single, clean metadata handler with logging
            if (data.event === "metadata") {
            console.log("🔍 Received metadata event from backend:", data);
            if (onMetadata) {
                onMetadata(data);
            }
            }

        // Token handler
        if (data.event === "token" && data.content) {
          onChunk(data.content);
        }
      } catch (e) {
        // Ignore invalid fragments
      }
    }
} 
}

}
}