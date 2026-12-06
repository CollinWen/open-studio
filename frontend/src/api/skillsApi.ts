/**
 * Calls to the backend's skill endpoint (backend/app/features/skills/routes.py):
 * the skills the owner can give an assistant, read from the assistant resources.
 * An assistant's picks are saved with the assistant (assistantsApi.ts).
 */

import type { Skill } from "../types/skill";
import { backendRequest } from "./backendRequest";

export const fetchSkills = () => backendRequest<Skill[]>("/api/skills");
