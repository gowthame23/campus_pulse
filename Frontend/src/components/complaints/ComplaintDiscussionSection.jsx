import { History, MessageSquare } from "lucide-react";
import Button from "../Button.jsx";
import Card from "../Card.jsx";
import Textarea from "../Textarea.jsx";
import { ROLES } from "../../utils/constants.js";
import { formatDate } from "../../utils/dateFormatter.js";

export default function ComplaintDiscussionSection({
  complaint,
  comments,
  user,
  handleCommentSubmit,
  commentText,
  setCommentText,
  isCommentInternal,
  setIsCommentInternal,
  submittingComment,
}) {
  return (
    <>
      {complaint.history && complaint.history.length > 0 && (
        <Card>
          <details className="group">
            <summary className="text-xs font-bold uppercase tracking-wider text-slate-400 dark:text-slate-500 flex items-center justify-between cursor-pointer list-none select-none">
              <span className="flex items-center gap-2">
                <History className="h-4 w-4 text-primary" />
                Activity & Audit History ({complaint.history.length})
              </span>
              <span className="text-slate-400 group-open:rotate-180 transition-transform text-[10px]">
                ▼
              </span>
            </summary>
            <div className="relative pl-6 space-y-3 before:absolute before:left-2 before:top-2 before:bottom-2 before:w-0.5 before:bg-slate-200 dark:before:bg-slate-800 mt-3 pt-3 border-t border-slate-100 dark:border-slate-800">
              {complaint.history.map((item, idx) => (
                <div key={idx} className="relative">
                  <span className="absolute -left-[22px] top-1.5 h-2.5 w-2.5 rounded-full border-2 border-white dark:border-[#101726] bg-primary" />
                  <div className="text-xs text-slate-800 dark:text-slate-200 font-medium">
                    {item.message}
                  </div>
                  <div className="text-[10px] text-slate-400 dark:text-slate-500 mt-0.5">
                    {formatDate(item.at)}
                  </div>
                </div>
              ))}
            </div>
          </details>
        </Card>
      )}

      <Card>
        <h2 className="text-xs font-bold uppercase tracking-wider text-slate-400 dark:text-slate-500 mb-4 flex items-center gap-2">
          <MessageSquare className="h-4 w-4 text-primary" />
          Discussion & Comments ({comments.length})
        </h2>

        <div className="grid gap-3 mb-4 max-h-80 overflow-y-auto pr-1">
          {comments.length === 0 ? (
            <p className="text-xs font-medium text-slate-400 dark:text-slate-500 py-3 text-center">
              No comments or questions posted yet.
            </p>
          ) : (
            comments.map((comment) => (
              <div
                key={comment.comment_id}
                className={`p-3 rounded-xl border text-sm transition-colors ${
                  comment.user_id === user?.user_id
                    ? "bg-primary/5 dark:bg-primary/10 border-primary/20 dark:border-primary/30 ml-6"
                    : "bg-slate-50/80 dark:bg-slate-800/60 border-slate-200/80 dark:border-slate-800 mr-6"
                }`}
              >
                <div className="flex items-center justify-between mb-1">
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-slate-800 dark:text-slate-200 text-xs">
                      {comment.user_id}
                    </span>
                    {comment.is_internal && (
                      <span className="text-[9px] font-semibold uppercase tracking-wider bg-amber-100 dark:bg-amber-950/40 text-amber-700 dark:text-amber-400 px-1.5 py-0.5 rounded-md border border-amber-200/50 dark:border-amber-900/50">
                        Internal Staff Note
                      </span>
                    )}
                  </div>
                  <span className="text-[10px] text-slate-400 dark:text-slate-500 font-medium">
                    {formatDate(comment.created_at)}
                  </span>
                </div>
                <p className="text-slate-700 dark:text-slate-300 font-normal leading-relaxed text-xs">
                  {comment.message}
                </p>
              </div>
            ))
          )}
        </div>

        <form
          onSubmit={handleCommentSubmit}
          className="flex gap-2 items-start border-t border-slate-100 dark:border-slate-800/80 pt-4"
        >
          <div className="flex-1">
            <Textarea
              placeholder="Post an update, clarify details, or ask a question..."
              value={commentText}
              onChange={(e) => setCommentText(e.target.value)}
              className="min-h-[55px] text-xs"
              required
            />
            {user?.role !== ROLES.STUDENT && (
              <label className="inline-flex items-center gap-2 mt-2 cursor-pointer select-none">
                <input
                  type="checkbox"
                  checked={isCommentInternal}
                  onChange={(e) => setIsCommentInternal(e.target.checked)}
                  className="rounded border-slate-300 dark:border-slate-700 text-primary focus:ring-primary/30 h-3.5 w-3.5"
                />
                <span className="text-[10px] font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider">
                  Internal Note (hidden from students)
                </span>
              </label>
            )}
          </div>
          <Button
            type="submit"
            variant="primary"
            disabled={submittingComment}
            className="font-semibold h-10 px-4 self-end shrink-0 text-xs"
          >
            Send
          </Button>
        </form>
      </Card>
    </>
  );
}
