<script lang="ts">
  import { points } from "../lib/format";
  import { linkify } from "../lib/links";
  import type { RoomConnection } from "../lib/room.svelte";
  import CommentTicket from "./CommentTicket.svelte";
  import EditTicket from "./EditTicket.svelte";
  import LinkedText from "./LinkedText.svelte";
  import type { Snapshot, TicketView } from "../lib/types";

  // snap and room let a facilitator edit or comment on the ticket in Jira from under its
  // description; the buttons show only when the snapshot carries `edit`.
  let {
    ticket,
    queue,
    snap = null,
    room = null,
  }: {
    ticket: TicketView;
    queue: Snapshot["queue"];
    snap?: Snapshot | null;
    room?: RoomConnection | null;
  } = $props();

  const editable = $derived(Boolean(snap?.edit && room));

  let expanded = $state(false);
  let overflowing = $state(false);
  let description = $state<HTMLDivElement | null>(null);

  // A new ticket starts collapsed. Every room update brings a fresh ticket object, so react to
  // its key, not the object: otherwise any vote collapses the description again (issue #43).
  const key = $derived(ticket.key);
  $effect(() => {
    void key;
    expanded = false;
    queueMicrotask(measure);
  });

  // Plain-text addresses in the description become links, each time it is rendered.
  $effect(() => {
    void ticket.description;
    if (description) linkify(description);
  });

  function measure() {
    if (!description) return;
    overflowing = description.scrollHeight > description.clientHeight + 1;
  }
</script>

<svelte:window onresize={() => !expanded && measure()} />

<section class="panel ticket" aria-label="Current ticket" data-tour="ticket">
  <div class="chips">
    {#if ticket.url}
      <a class="key" href={ticket.url} target="_blank" rel="noopener noreferrer">{ticket.key}</a>
    {:else}
      <span class="key">{ticket.key}</span>
    {/if}
    {#if ticket.type}<span class="chip">{ticket.type}</span>{/if}
    {#if ticket.priority}<span class="chip">{ticket.priority} priority</span>{/if}
    {#if ticket.epic}<span class="chip">Epic: {ticket.epic}</span>{/if}
    {#if ticket.parent}
      {@const label = `Part of ${ticket.parent.key}: ${ticket.parent.summary}`}
      {#if ticket.parent.url}
        <a class="chip parent" href={ticket.parent.url} target="_blank" rel="noopener noreferrer"
          >{label}</a
        >
      {:else}
        <span class="chip parent">{label}</span>
      {/if}
    {/if}
    {#if ticket.reporter}<span class="chip">Reporter: {ticket.reporter}</span>{/if}
    {#each ticket.labels as label (label)}<span class="chip chip-outline">{label}</span>{/each}
    <span class="position">Ticket {queue.position} of {queue.length}</span>
  </div>
  <h1><LinkedText text={ticket.summary} /></h1>
  {#if ticket.estimate !== undefined}
    <p class="result">Jira has it at {points(ticket.estimate)}. Confirming replaces that.</p>
  {/if}
  {#if ticket.result.status === "estimated" && ticket.result.points !== null}
    <p class="result">Estimated earlier at {points(ticket.result.points)}.</p>
  {:else if ticket.result.status === "skipped"}
    <p class="result">Skipped earlier.</p>
  {/if}
  {#if ticket.description}
    <!-- Jira's rendered HTML, sanitized on the server (app/jira/html.py). -->
    <div
      id="ticket-description"
      class="description"
      class:collapsed={!expanded}
      bind:this={description}
    >
      {@html ticket.description}
    </div>
  {/if}
  {#if (ticket.description && (overflowing || expanded)) || editable}
    <div class="foot">
      {#if ticket.description && (overflowing || expanded)}
        <button
          class="more"
          type="button"
          aria-expanded={expanded}
          aria-controls="ticket-description"
          onclick={() => (expanded = !expanded)}>{expanded ? "Show less" : "Show more"}</button
        >
      {/if}
      {#if editable && snap && room}
        <div class="jira">
          <EditTicket {snap} {room} /><CommentTicket {snap} {room} />
        </div>
      {/if}
    </div>
  {/if}
</section>

<style>
  .ticket {
    padding: 20px;
    gap: 10px;
  }
  .chips {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
  }
  .key {
    font-weight: 600;
  }
  .chip {
    padding: 2px 10px;
    border-radius: 999px;
    background: var(--chip);
    font-size: 13px;
    color: var(--text-2);
  }
  .parent {
    max-width: 100%;
    overflow-wrap: anywhere;
  }
  a.chip {
    color: var(--link);
  }
  .chip-outline {
    background: none;
    border: 1px solid var(--border-strong);
  }
  .position {
    margin-left: auto;
    font-size: 13px;
    font-weight: 600;
    color: var(--text-3);
  }
  h1 {
    margin: 0;
    font-family: var(--font-display);
    font-weight: 700;
    font-size: 26px;
    line-height: 1.2;
    text-wrap: pretty;
    overflow-wrap: anywhere;
  }
  .result {
    margin: 0;
    font-size: 14px;
    font-weight: 600;
    color: var(--text-3);
  }
  .description {
    margin: 0;
    color: var(--text-2);
    max-width: 72ch;
    text-wrap: pretty;
    overflow-wrap: anywhere;
  }
  .description :global(p),
  .description :global(ul),
  .description :global(ol),
  .description :global(pre),
  .description :global(blockquote) {
    margin: 0 0 8px;
  }
  .description :global(pre) {
    white-space: pre-wrap;
  }
  .description :global(:last-child) {
    margin-bottom: 0;
  }
  .collapsed {
    /* Three lines. line-clamp does not clamp across the paragraphs Jira renders. */
    max-height: calc(3 * 1.45em);
    overflow: hidden;
  }
  /* Phone: the header shows the position; a smaller title and two lines of description. */
  @media (max-width: 640px) {
    .ticket {
      padding: 14px 16px;
      gap: 6px;
    }
    .position {
      display: none;
    }
    .chip {
      font-size: 12px;
      padding: 1px 8px;
    }
    h1 {
      font-size: 20px;
    }
    .collapsed {
      max-height: calc(2 * 1.45em);
    }
  }
  .foot {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 4px 12px;
  }
  .jira {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-left: auto;
  }
  .more {
    align-self: flex-start;
    min-height: 44px;
    padding: 0;
    border: none;
    background: none;
    color: var(--link);
    font-weight: 600;
  }
</style>
