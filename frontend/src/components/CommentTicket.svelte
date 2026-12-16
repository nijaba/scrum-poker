<script lang="ts">
  import type { RoomConnection } from "../lib/room.svelte";
  import type { Snapshot } from "../lib/types";

  // Comment in Jira: a comment on the current ticket, leaving its description and priority as
  // they are (design.md, "Editing a ticket from the room"). The server checks it again.
  let { snap, room }: { snap: Snapshot; room: RoomConnection } = $props();

  let dialog = $state<HTMLDialogElement | null>(null);
  let key = $state("");
  let comment = $state("");
  let problem = $state<string | null>(null);
  let pending = $state(false);
  let sentAt = 0;

  const where = $derived(snap.demo ? "the demo backlog" : "Jira");
  const moved = $derived((dialog?.open ?? false) && snap.ticket?.key !== key);

  function start(): void {
    if (!snap.edit) return;
    key = snap.edit.key;
    comment = "";
    problem = null;
    pending = false;
    dialog?.showModal();
  }

  function save(): void {
    if (!comment.trim()) {
      problem = "Write a comment first.";
      return;
    }
    problem = null;
    pending = true;
    sentAt = room.reply?.seq ?? 0;
    room.send({ type: "edit_ticket", key, comment });
  }

  $effect(() => {
    const reply = room.reply;
    if (!pending || !reply || reply.seq <= sentAt) return;
    pending = false;
    if (reply.kind === "notice") dialog?.close();
    else problem = reply.text; // the dialog keeps what was typed
  });
</script>

{#if snap.edit}<button
  class="btn btn-small"
  type="button"
  disabled={!snap.ticket}
  title="Add a comment to this ticket in {where}"
  onclick={start}>Comment in Jira</button
  >{/if}
<dialog class="comment" bind:this={dialog} aria-labelledby="comment-title">
  <h2 id="comment-title">Comment on {key} in {where}</h2>
  {#if moved}
    <p class="warning" role="status">The room has moved on to another ticket.</p>
  {/if}
  <label class="field">
    <span>Comment</span>
    <textarea rows="5" bind:value={comment} spellcheck="true"></textarea>
    <span class="hint">Markdown: **bold**, *italic*, `code`, [link](https://…), - lists.</span>
  </label>
  {#if problem}
    <p class="warning" role="alert">{problem}</p>
  {/if}
  <div class="confirm-actions">
    <button class="btn" type="button" onclick={() => dialog?.close()}>Cancel</button>
    <button class="btn btn-primary" type="button" disabled={pending || moved} onclick={save}
      >{pending ? "Adding…" : "Add comment"}</button
    >
  </div>
</dialog>

<style>
  .comment {
    width: min(560px, calc(100vw - 32px));
    max-height: calc(100dvh - 32px);
    overflow: auto;
    box-sizing: border-box;
    padding: 20px;
    border: 1px solid var(--border);
    border-radius: 12px;
    background: var(--surface);
    color: var(--ink);
  }
  .comment::backdrop {
    background: rgb(8 12 10 / 55%);
  }
  .comment h2 {
    margin: 0 0 12px;
    font-family: var(--font-display);
    font-size: 19px;
  }
  .comment p {
    margin: 0 0 10px;
    font-size: 15px;
    line-height: 1.45;
  }
  .field {
    display: grid;
    gap: 6px;
    margin-bottom: 14px;
    font-size: 14px;
    font-weight: 600;
  }
  .field textarea {
    font: inherit;
    font-weight: 400;
    font-size: 15px;
    line-height: 1.45;
    color: var(--ink);
    background: var(--surface);
    border: 1px solid var(--border-strong);
    border-radius: 8px;
    padding: 8px 10px;
    min-height: 44px;
    box-sizing: border-box;
    width: 100%;
    resize: vertical;
  }
  .hint {
    font-weight: 400;
    font-size: 13px;
    color: var(--text-2);
  }
  .warning {
    color: var(--danger);
  }
  .confirm-actions {
    display: flex;
    justify-content: flex-end;
    gap: 10px;
    margin-top: 6px;
  }
  .confirm-actions .btn {
    min-height: 44px;
  }
</style>
