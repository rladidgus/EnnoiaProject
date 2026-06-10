import { NextResponse } from "next/server";
import type { BarrierFreeDashboardResponse } from "@/types";

interface FilterBody {
  locationText?: string;
  mapX?: number | null;
  mapY?: number | null;
  radius?: number;
  userTypes?: string[];
  conditions?: string[];
  preferences?: string[];
  excludes?: string[];
  courseRecommend?: boolean;
}

function buildQuery(body: FilterBody): string {
  const location = body.locationText || "서울역";
  const radius = (body.radius || 3000) / 1000;

  const conditionMap: Record<string, string> = {
    route: "경사로/보행로 접근",
    elevator: "엘리베이터",
    restroom: "장애인 화장실",
    babycar: "유모차 대여",
    pet: "반려동물 동반",
    pet_allowed: "반려동물 동반",
  };
  const userTypeMap: Record<string, string> = {
    wheelchair: "휠체어 이용자",
    senior: "고령자",
    baby: "영유아 동반자",
    infant: "영유아 동반자",
    pet: "반려동물 동반자",
    pet_companion: "반려동물 동반자",
    general: "일반 동행자",
  };

  const conditions = (body.conditions || []).map((c) => conditionMap[c] || c);
  const userTypes = (body.userTypes || []).map((t) => userTypeMap[t] || t);

  let query = `${location} 주변 반경 ${radius}km 내에서 조건에 맞는 배리어프리 방문 장소를 추천해줘.`;
  if (typeof body.mapX === "number" && typeof body.mapY === "number") {
    query += ` 기준 좌표는 mapX=${body.mapX}, mapY=${body.mapY}야. mapX와 mapY가 제공되었으므로 resolveLocation을 호출하지 말고 이 좌표를 기준으로 searchBarrierFreePlaces를 호출해줘.`;
  }
  if (userTypes.length > 0) query += ` 사용자 유형: ${userTypes.join(", ")}.`;
  if (conditions.length > 0) query += ` 필수 조건: ${conditions.join(", ")}.`;
  if (body.userTypes?.includes("pet") || body.conditions?.includes("pet"))
    query += " 반려동물 동반 가능 여부도 확인해줘.";
  if (body.courseRecommend) query += " 하루 코스로 추천해줘.";
  query += ` 입력 데이터(JSON): ${JSON.stringify({
    locationText: location,
    originText: null,
    destinationText: location,
    mapX: body.mapX ?? null,
    mapY: body.mapY ?? null,
    radius: body.radius || 3000,
    userTypes: body.userTypes || [],
    requiredConditions: body.conditions || [],
    optionalConditions: body.preferences || [],
    companionPreferences: body.preferences || [],
    excludeConditions: body.excludes || [],
    needsCourse: body.courseRecommend || false,
    strictRequiredOnly: (body.conditions?.length || 0) > 0,
  })}.`;
  query +=
    " 최종 응답 JSON에는 null 값을 사용하지 말고, 모르는 문자열은 \"확인 필요\", 모르는 숫자는 -1로 반환해줘.";
  query +=
    " 최종 출력은 반드시 유효한 JSON 객체 하나만 반환해줘. 설명문, 마크다운, 중간 Agent 결과, 코드블록은 출력하지 마.";
  query +=
    " cards는 최대 5개, excludedPlaces는 최대 5개만 포함하고 나머지는 warnings에 요약해줘.";

  return query;
}

function fallbackQuery(body: FilterBody): BarrierFreeDashboardResponse["query"] {
  return {
    locationText: body.locationText || "서울역",
    originText: null,
    destinationText: body.locationText || "서울역",
    mapX: body.mapX ?? null,
    mapY: body.mapY ?? null,
    radius: body.radius || 3000,
    userTypes: body.userTypes || [],
    requiredConditions: body.conditions || [],
    optionalConditions: body.preferences || [],
    petRequired:
      body.userTypes?.includes("pet") === true ||
      body.conditions?.includes("pet") === true,
    companionPreferences: body.preferences || [],
    excludeConditions: body.excludes || [],
    needsCourse: body.courseRecommend || false,
    strictRequiredOnly: (body.conditions?.length || 0) > 0,
  };
}

function sortAndLimitCards(
  cards: BarrierFreeDashboardResponse["cards"] | undefined,
): BarrierFreeDashboardResponse["cards"] {
  return [...(cards ?? [])]
    .sort((a, b) => {
      const scoreDiff = (b.score ?? -1) - (a.score ?? -1);
      if (scoreDiff !== 0) return scoreDiff;

      const aDistance =
        typeof a.distance === "number" && a.distance >= 0
          ? a.distance
          : Number.POSITIVE_INFINITY;
      const bDistance =
        typeof b.distance === "number" && b.distance >= 0
          ? b.distance
          : Number.POSITIVE_INFINITY;
      return aDistance - bDistance;
    })
    .slice(0, 5);
}

function limitExcludedPlaces(
  excludedPlaces: BarrierFreeDashboardResponse["excludedPlaces"] | undefined,
): BarrierFreeDashboardResponse["excludedPlaces"] {
  return [...(excludedPlaces ?? [])].slice(0, 5);
}

function parseAgentContent(content: unknown): unknown {
  if (typeof content !== "string") return content;
  const trimmed = content.trim();
  const withoutFence = trimmed
    .replace(/^```(?:json)?\s*/i, "")
    .replace(/\s*```$/i, "")
    .trim();
  try {
    return JSON.parse(withoutFence);
  } catch {
    const candidates = extractJsonObjects(withoutFence);
    const dashboard = [...candidates]
      .reverse()
      .find(
        (candidate) =>
          candidate &&
          typeof candidate === "object" &&
          "summary" in candidate &&
          "query" in candidate &&
          "cards" in candidate,
      );
    if (dashboard) return dashboard;

    throw new Error("카드 응답 JSON을 찾지 못했습니다.");
  }
}

function extractJsonObjects(text: string): unknown[] {
  const objects: unknown[] = [];
  let start = -1;
  let depth = 0;
  let inString = false;
  let escaped = false;

  for (let i = 0; i < text.length; i += 1) {
    const char = text[i];

    if (inString) {
      if (escaped) {
        escaped = false;
      } else if (char === "\\") {
        escaped = true;
      } else if (char === '"') {
        inString = false;
      }
      continue;
    }

    if (char === '"') {
      inString = true;
      continue;
    }

    if (char === "{") {
      if (depth === 0) start = i;
      depth += 1;
      continue;
    }

    if (char === "}" && depth > 0) {
      depth -= 1;
      if (depth === 0 && start >= 0) {
        const candidate = text.slice(start, i + 1);
        try {
          objects.push(JSON.parse(candidate));
        } catch {
          // Ignore partial or non-dashboard JSON fragments.
        }
        start = -1;
      }
    }
  }

  return objects;
}

function contentToText(content: unknown): string {
  if (typeof content === "string") return content;
  if (Array.isArray(content)) {
    return content
      .map((item) => {
        if (typeof item === "string") return item;
        if (item && typeof item === "object" && "text" in item) {
          return String((item as { text: unknown }).text ?? "");
        }
        return "";
      })
      .join("");
  }
  return "";
}

function extractTextFromChunk(chunk: unknown): string {
  if (typeof chunk === "string") return chunk;
  if (!chunk || typeof chunk !== "object") return "";

  const record = chunk as Record<string, unknown>;
  const choices = record.choices;
  if (Array.isArray(choices) && choices[0] && typeof choices[0] === "object") {
    const choice = choices[0] as Record<string, unknown>;
    const delta = choice.delta as Record<string, unknown> | undefined;
    const message = choice.message as Record<string, unknown> | undefined;
    return (
      contentToText(delta?.content) ||
      contentToText(message?.content) ||
      contentToText(choice.text)
    );
  }

  const message = record.message as Record<string, unknown> | undefined;
  const data = record.data as Record<string, unknown> | undefined;
  return (
    contentToText(record.content) ||
    contentToText(record.text) ||
    contentToText(record.answer) ||
    contentToText(message?.content) ||
    contentToText(data?.content) ||
    contentToText(data?.text) ||
    contentToText(data?.message)
  );
}

function parseSseText(text: string): string {
  const events = text.split(/\n\n+/);
  const parts: string[] = [];

  for (const event of events) {
    const dataLines = event
      .split(/\n/)
      .filter((line) => line.startsWith("data:"))
      .map((line) => line.replace(/^data:\s?/, ""));

    if (dataLines.length === 0) continue;
    const dataText = dataLines.join("\n").trim();
    if (!dataText || dataText === "[DONE]") continue;

    try {
      const parsed = JSON.parse(dataText);
      const extracted = extractTextFromChunk(parsed);
      if (extracted) parts.push(extracted);
    } catch {
      if (dataText.startsWith("{") || dataText.startsWith("[")) {
        parts.push(dataText);
      }
    }
  }

  return parts.join("");
}

async function readEnnoiaContent(response: Response): Promise<string> {
  const text = await response.text();
  console.log("[/api/tour] Ennoia 원본 응답:", text.slice(0, 1000));

  if (text.trimStart().startsWith("event:")) {
    return parseSseText(text);
  }

  try {
    const parsed = JSON.parse(text);
    return extractTextFromChunk(parsed);
  } catch {
    return text;
  }
}

export async function POST(request: Request) {
  let body: FilterBody = {};
  try {
    body = (await request.json()) as FilterBody;
  } catch {
    body = {};
  }

  const apiKey = process.env.ENNOIA_API_KEY;
  const project = process.env.ENNOIA_PROJECT;
  const hash = process.env.ENNOIA_AGENT_HASH;

  if (!apiKey || !project || !hash) {
    console.error("[/api/tour] Ennoia 환경변수 누락:", {
      apiKey: !!apiKey,
      project: !!project,
      hash: !!hash,
    });
    return NextResponse.json(
      { success: false, error: "Ennoia 환경변수가 설정되지 않았습니다." },
      { status: 500 },
    );
  }

  const query = buildQuery(body);
  console.log("[/api/tour] Ennoia 요청 쿼리:", query);

  try {
    const res = await fetch(
      "https://api.ennoia.so/api/llm-orchestrator/chat/stream/5dabb8f6b3/5",
      {
        method: "POST",
        headers: {
          project,
          apiKey,
          "Content-Type": "application/json; charset=utf-8",
        },
        body: JSON.stringify({
          hash,
          params: {},
          messages: [
            {
              role: "user",
              content: [{ type: "text", text: query }],
            },
          ],
        }),
        cache: "no-store",
      },
    );

    if (!res.ok) {
      const text = await res.text();
      console.error(
        "[/api/tour] Ennoia HTTP 오류:",
        res.status,
        text,
      );
      return NextResponse.json(
        {
          success: false,
          error: `Ennoia API 오류: ${res.status}`,
          detail: text,
        },
        { status: 500 },
      );
    }

    const content = await readEnnoiaContent(res);

    let result: BarrierFreeDashboardResponse;
    try {
      const parsed = parseAgentContent(content) as Partial<BarrierFreeDashboardResponse>;
      result = {
        summary: parsed.summary ?? "결과를 가져왔습니다.",
        query: parsed.query ?? fallbackQuery(body),
        cards: sortAndLimitCards(parsed.cards),
        excludedPlaces: limitExcludedPlaces(parsed.excludedPlaces),
        warnings: parsed.warnings ?? [],
      };
    } catch {
      console.warn("[/api/tour] JSON 파싱 실패, 텍스트 응답 처리");
      result = {
        summary:
          "응답 JSON 형식이 완전하지 않아 결과를 표시하지 못했습니다. 조건이나 반경을 줄여 다시 검색해 주세요.",
        query: fallbackQuery(body),
        cards: [],
        excludedPlaces: [],
        warnings: [
          "Ennoia 응답이 유효한 카드 JSON 형식으로 닫히지 않았습니다.",
          "반경이 넓거나 제외 장소가 많으면 응답이 길어져 파싱이 실패할 수 있습니다.",
        ],
      };
    }

    return NextResponse.json({ success: true, ...result });
  } catch (error: unknown) {
    const message = error instanceof Error ? error.message : "알 수 없는 오류";
    console.error("[/api/tour] 예외:", message);
    return NextResponse.json(
      { success: false, error: message },
      { status: 500 },
    );
  }
}
