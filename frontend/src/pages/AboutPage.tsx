/**
 * AboutPage ( /about ): the welcome text from the project brief, laid out
 * the way an entry page reads: a title field, then under the hang line
 * the first line set large as a lead and the rest as running text across
 * half the page (the same .prose and .is-lead as an entry's notes).
 * Edit the words here directly.
 */

import { LabelRow } from "../components/LabelRow";
import { SiteFooter } from "../components/SiteFooter";

export function AboutPage() {
  return (
    <>
      <main>
        <header className="title-field">
          <h1 className="display title-field-title">About</h1>
        </header>
        <LabelRow>
          <p className="prose is-lead about-lead">
            Welcome. This is a working collection of things I make and things I'm curious about.
          </p>
          <div className="prose about-text">
            <p>
              You'll find computer science, cooking experiments, art, and everything in between. Part portfolio, part
              sketchbook.
            </p>
            <p>
              I've never been great at showing the things I find meaningful, so this is partly an experiment in doing
              that, and partly a look at how I organize my own life. It's always in progress.
            </p>
            <p>
              Each piece links to others related in meaning, whatever they're made of: a coding project can lead to a
              recipe.
            </p>
            <p>If something here catches your eye, I'd love to talk about it. Send me a note.</p>
          </div>
        </LabelRow>
      </main>
      <SiteFooter />
    </>
  );
}
