/**
 * CommentIndex: the studio's "comments": what assistants (and the owner) have
 * written on entries. By default only the questions waiting on the owner;
 * "every comment" (?show=all) shows them all, newest first. A search over
 * the text (?q=), and ?assistant=, ?run= (from an assistant's or a run's page) or
 * ?mentioning= (what's addressed to one assistant: its inbox)
 * narrow it, each shown as a filled oval that clears it. Rows or grid
 * (StudioViewChoice). A list of comments (CommentList), each linking to its entry's thread, where the
 * owner answers; more load a page at a time.
 *
 * An open question can be answered right in the rows (CommentList's
 * "reply"), and StudioPage's count goes down with it (onAnswered).
 *
 * Used by StudioPage. Comments are private: only the owner and assistants see them.
 */

import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { fetchComments } from "../../api/commentsApi";
import { ControlBand } from "../../components/ControlBand";
import { LabelRow } from "../../components/LabelRow";
import { LoadingMark } from "../../components/LoadingMark";
import { LoadingWord } from "../../components/LoadingWord";
import { SearchField } from "../../components/SearchField";
import { WordChoice } from "../../components/WordChoice";
import type { Comment } from "../../types/comment";
import { CommentList } from "./CommentList";
import { StudioViewChoice, useStudioView } from "./StudioViewChoice";

const PAGE_SIZE = 50;

interface Props {
  /** Called after a question is answered in the list, so the page can update its count. */
  onAnswered: () => void;
}

export function CommentIndex({ onAnswered }: Props) {
  const [params, setParams] = useSearchParams();
  const view = useStudioView();
  const showAll = params.get("show") === "all";
  const query = params.get("q") ?? "";
  const assistant = params.get("assistant") ?? "";
  const run = params.get("run") ?? "";
  const mentioning = params.get("mentioning") ?? "";
  // null while on its way, so the large studio mark can hold its place.
  const [comments, setComments] = useState<Comment[] | null>(null);
  const [hasMore, setHasMore] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const filters = { open: !showAll, q: query, assistant, run, mentioning };

  useEffect(() => {
    setComments(null);
    fetchComments({ open: !showAll, q: query, assistant, run, mentioning })
      .then((page) => {
        setComments(page);
        setHasMore(page.length === PAGE_SIZE);
      })
      .catch(() => setComments([]));
  }, [showAll, query, assistant, run, mentioning]);

  const loadMore = () => {
    setLoadingMore(true);
    fetchComments({ ...filters, before: comments?.[comments.length - 1]?.created_at })
      .then((page) => {
        setComments((shown) => [...(shown ?? []), ...page]);
        setHasMore(page.length === PAGE_SIZE);
      })
      .catch(console.error)
      .finally(() => setLoadingMore(false));
  };

  /** Set one pick in the address (empty removes it). Typing replaces history instead of adding to it. */
  const setParam = (name: string, value: string) =>
    setParams(
      (current) => {
        const next = new URLSearchParams(current);
        if (value) next.set(name, value);
        else next.delete(name);
        return next;
      },
      { replace: name === "q" },
    );

  const picks: [string, string][] = [
    [assistant && `${assistant}'s`, "assistant"],
    [run && `run ${run}`, "run"],
    [mentioning && `to @${mentioning}`, "mentioning"],
  ];

  return (
    <>
      <ControlBand
        label="Comments"
        controls={
          <div className="browse-controls">
            <SearchField value={query} onSearch={(words) => setParam("q", words)} placeholder="words in a comment" />
            <StudioViewChoice />
            <span className="word-list" role="group" aria-label="show">
              <WordChoice label="waiting on you" active={!showAll} onPick={() => setParam("show", "")} />
              <WordChoice label="every comment" active={showAll} onPick={() => setParam("show", "all")} />
            </span>
            <span className="word-list is-ovals">
              {picks.map(
                ([label, name]) =>
                  label && <WordChoice key={name} label={label} look="oval" active onPick={() => setParam(name, "")} />,
              )}
            </span>
          </div>
        }
      />
      <LabelRow wide>
        {comments === null && <LoadingMark />}
        {comments && (
          <CommentList
            comments={comments}
            view={view}
            onAnswered={onAnswered}
            empty={showAll ? "No comments match that." : "Nothing is waiting on you: every question has an answer."}
          />
        )}
        {hasMore && !loadingMore && (
          <button type="button" className="quiet" onClick={loadMore}>
            more
          </button>
        )}
        {loadingMore && <LoadingWord />}
      </LabelRow>
    </>
  );
}
