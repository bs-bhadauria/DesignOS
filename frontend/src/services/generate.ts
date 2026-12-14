import { API_BASE_URL } from "./api";

export interface GenerateRequest {
  prompt: string;
  files?: File[];
}

export interface GenerateResponse {
  success: boolean;
  request_id: string;
  status: string;
  html: string;
}

export async function generateDocument(
  data: GenerateRequest
): Promise<GenerateResponse> {
  const formData = new FormData();
  formData.append("prompt", data.prompt);
  
  if (data.files && data.files.length > 0) {
    data.files.forEach((file) => {
      formData.append("files", file);
    });
  }

  const response = await fetch(`${API_BASE_URL}/api/v1/generate`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    let detail = `Server returned ${response.status}`;
    try {
      const errJson = await response.json();
      if (errJson?.detail) {
        detail = errJson.detail;
      }
    } catch {
      // Fallback to status message if body is not JSON
    }
    throw new Error(detail);
  }

  const result = await response.json();
  return result;
}
