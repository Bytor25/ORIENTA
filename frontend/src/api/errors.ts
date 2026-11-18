export interface ProblemDetails {
  type?: string;
  title?: string;
  status?: number;
  detail?: string;
  instance?: string;
  errors?: Record<string, string[]>;
}

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
    public detail?: string,
    public fieldErrors?: Record<string, string[]>,
  ) {
    super(message);
  }
}

export async function toApiError(response: Response): Promise<ApiError> {
  const fallbackMessage = "No fue posible consultar la plataforma";

  try {
    const body = (await response.json()) as
      ProblemDetails | { detail?: string | Array<{ loc?: Array<string | number>; msg?: string }> };

    if (Array.isArray((body as { detail?: unknown }).detail)) {
      const details = (body as { detail: Array<{ loc?: Array<string | number>; msg?: string }> })
        .detail;
      const fieldErrors: Record<string, string[]> = {};

      details.forEach((item) => {
        const field = item.loc?.[item.loc.length - 1];
        if (typeof field === "string") {
          fieldErrors[field] = [...(fieldErrors[field] ?? []), item.msg ?? "Valor invalido"];
        }
      });

      return new ApiError(
        "Hay errores de validacion en la solicitud",
        response.status,
        undefined,
        fieldErrors,
      );
    }

    const problem = body as ProblemDetails;
    return new ApiError(
      problem.title ?? problem.detail ?? fallbackMessage,
      response.status,
      problem.detail,
      problem.errors,
    );
  } catch {
    return new ApiError(fallbackMessage, response.status);
  }
}
