/**
 * Calls to the backend's phone link (owner only): see it, link a number (the
 * studio texts it a code), confirm the code, and unlink.
 */

import type { PhoneLink } from "../types/texting";
import { backendRequest } from "./backendRequest";

export const fetchPhoneLink = () => backendRequest<PhoneLink>("/api/texting/link");

export const startPhoneLink = (phone: string) =>
  backendRequest<PhoneLink>("/api/texting/link", { method: "POST", body: JSON.stringify({ phone }) });

export const confirmPhoneLink = (code: string) =>
  backendRequest<PhoneLink>("/api/texting/link/confirm", { method: "POST", body: JSON.stringify({ code }) });

export const unlinkPhone = () => backendRequest<PhoneLink>("/api/texting/link", { method: "DELETE" });
