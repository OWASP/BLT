// Issue forms are open to everyone, and these workflows commit to main and deploy. So a request is
// processed only when a maintainer adds the `approved` label; the forge lets only owners and issue
// managers change labels on an existing issue.
import { comment } from "../../../scripts/actions/forge.mjs";

export const APPROVED = "approved";

/** True when this event is a maintainer adding the `approved` label. */
export function isApproval(event) {
  return event?.action === "labeled" && String(event.label?.name ?? event.label ?? "").toLowerCase() === APPROVED;
}

/** Returns true when the request may be processed; tells a new request what happens next. */
export async function requireApproval(event, say = comment) {
  if (isApproval(event)) return true;
  if (event?.action === "opened") {
    await say(event.issue.number, `👀 Your request has been received. A maintainer will review it and add the \`${APPROVED}\` label, and it is then added to the platform automatically.`);
  }
  console.log(`Waiting for a maintainer to add the "${APPROVED}" label.`);
  return false;
}
