/**
 * PhoneLinkSetting: the settings page's "Phone" section, so the owner can text
 * the studio (from their phone, as the owner: add entries, ask about the
 * studio, start a run). Type the number and "link": the studio texts it a code
 * from its Linq line; type the code back and "confirm". Once linked it shows
 * your phone and the studio's line to text, with "unlink" at the section's
 * end. Without a Linq line on the backend it says texting is off. Each step is
 * a row on the page's columns, like the models below it.
 *
 * Used by StudioSettings. The rules (codes, who may text) are the backend's
 * features/texting/.
 */

import { useEffect, useState } from "react";
import { confirmPhoneLink, fetchPhoneLink, startPhoneLink, unlinkPhone } from "../../api/textingApi";
import { LoadingWord } from "../../components/LoadingWord";
import { PageSection } from "../../components/PageSection";
import type { PhoneLink } from "../../types/texting";
import { formatPhone } from "./formatPhone";

const WAIT = "…";

export function PhoneLinkSetting() {
  const [link, setLink] = useState<PhoneLink | null>(null);
  const [phone, setPhone] = useState("");
  const [code, setCode] = useState("");
  const [status, setStatus] = useState("");

  useEffect(() => {
    fetchPhoneLink()
      .then(setLink)
      .catch((error) => setStatus(error instanceof Error ? error.message : String(error)));
  }, []);

  async function act(call: () => Promise<PhoneLink>, done: string) {
    setStatus(WAIT);
    try {
      setLink(await call());
      setCode("");
      setStatus(done);
    } catch (error) {
      setStatus(error instanceof Error ? error.message : String(error));
    }
  }

  const note = status === WAIT ? <LoadingWord>working</LoadingWord> : status;

  if (!link || !link.texting_on)
    return (
      <PageSection caption="Phone">
        <p className="setting-note">
          {!link
            ? status || <LoadingWord />
            : "Texting is off: the studio has no Linq line yet (LINQ_API_KEY, LINQ_PHONE_NUMBER and LINQ_WEBHOOK_SECRET on the backend)."}
        </p>
      </PageSection>
    );

  const undo =
    link.state === "none" ? undefined : (
      <button type="button" className="square quiet" onClick={() => act(unlinkPhone, "")}>
        {link.state === "linked" ? "unlink" : "cancel"}
      </button>
    );
  return (
    <PageSection caption="Phone" actions={undo}>
      <p className="setting-note">
        Text the studio from your phone to add entries, ask about it or start runs. Texts from your phone act as you.
      </p>
      {link.state === "linked" && (
        <>
          <div className="setting-row">
            <span className="setting-name">your phone</span>
            <span className="setting-field">{formatPhone(link.phone)}</span>
            <p className="setting-about">Linked. {note}</p>
          </div>
          <div className="setting-row">
            <span className="setting-name">studio's line</span>
            <span className="setting-field">{formatPhone(link.studio_number)}</span>
            <p className="setting-about">Text this number. Save it as a contact.</p>
          </div>
        </>
      )}
      {link.state === "waiting" && (
        <form
          className="setting-row"
          onSubmit={(event) => (event.preventDefault(), act(() => confirmPhoneLink(code), ""))}
        >
          <label className="setting-name" htmlFor="phone-code">
            code
          </label>
          <span className="setting-field">
            <input
              id="phone-code"
              value={code}
              inputMode="numeric"
              autoComplete="one-time-code"
              placeholder="six digits"
              onChange={(event) => setCode(event.target.value)}
            />
            <button type="submit" className="square is-primary" disabled={!code.trim()}>
              confirm
            </button>
          </span>
          <p className="setting-about">
            A code went to {formatPhone(link.phone)}. It works for 10 minutes. {note}
          </p>
        </form>
      )}
      {link.state === "none" && (
        <form
          className="setting-row"
          onSubmit={(event) => (event.preventDefault(), act(() => startPhoneLink(phone), ""))}
        >
          <label className="setting-name" htmlFor="phone-number">
            your phone
          </label>
          <span className="setting-field">
            <input
              id="phone-number"
              value={phone}
              type="tel"
              autoComplete="tel"
              placeholder="+1 555 123 4567"
              onChange={(event) => setPhone(event.target.value)}
            />
            <button type="submit" className="square is-primary" disabled={!phone.trim()}>
              link
            </button>
          </span>
          <p className="setting-about">The studio texts it a code to confirm it's yours. {note}</p>
        </form>
      )}
    </PageSection>
  );
}
