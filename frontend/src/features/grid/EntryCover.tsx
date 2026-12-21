/**
 * EntryCover: the picture shown for an entry in the grid. The first media
 * item, using its smaller thumbnail when it has one (so the grid loads fast
 * and embeds like YouTube show a still instead of a player); with `full`
 * (the carousel's large stage), an uploaded picture itself.
 * Videos play silently on loop, like a moving picture, but only while on
 * screen (CoverVideo), fetching just enough to start; pictures
 * fade in as they load. A write-up has no picture, so it has no cover; EntryCard sets
 * its title large instead. A picture waits until it nears the screen, except
 * on the first screen (`firstScreen`), where it's asked for at once and first.
 */

import { FadeInImage } from "../../components/FadeInImage";
import type { MediaItem } from "../../types/entry";
import { CoverVideo } from "./CoverVideo";

interface Props {
  media: MediaItem[];
  title: string;
  /** The carousel's large stage: an uploaded picture itself. */
  full?: boolean;
  /** On the first screen: asked for at once, ahead of the others. */
  firstScreen?: boolean;
}

export function EntryCover({ media, title, full = false, firstScreen = false }: Props) {
  const cover = media[0];
  if (!cover || cover.type === "html") return null;
  const extra = media.length > 1 ? ` (+${media.length - 1})` : "";
  if (cover.type === "video" && !cover.thumbnail_url) return <CoverVideo src={cover.url} label={title + extra} />;
  const src = full && cover.type === "image" ? cover.url : cover.thumbnail_url || cover.url;
  return (
    <FadeInImage
      className="entry-cover"
      src={src}
      alt={title + extra}
      loading={firstScreen ? "eager" : "lazy"}
      fetchPriority={firstScreen ? "high" : "auto"}
    />
  );
}
