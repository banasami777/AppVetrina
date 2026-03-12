import { publicApi } from "./api";
import type { Tag } from "../types";


export async function getTags() {
  const response = await publicApi.get<Tag[]>("/tags");
  return response.data;
}
