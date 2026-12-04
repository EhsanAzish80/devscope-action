const fs = require('node:fs');

module.exports = async function postComment({ github, context, core }) {
  const env = process.env;
  const seconds = Number(env.DEVSCOPE_SCAN_TIME);
  const scanTime = env.DEVSCOPE_SCAN_TIME && Number.isFinite(seconds) ? `${seconds.toFixed(2)}s` : 'unavailable';
  const marker = '<!-- devscope-action-comment -->';
  let comparison = env.DEVSCOPE_COMPARISON_REPORT
    ? fs.readFileSync(env.DEVSCOPE_COMPARISON_REPORT, 'utf8') : '';
  if (comparison.length > 50000) {
    comparison = comparison.slice(0, 50000) + '\n\n_Comparison truncated; see the full job summary._';
  }
  const body = `${marker}\n## Devscope Report\n\n**Heuristic grade:** ${env.DEVSCOPE_GRADE}  \n**Risk:** ${env.DEVSCOPE_RISK}  \n**Onboarding:** ${env.DEVSCOPE_ONBOARDING}  \n**Scan time:** ${scanTime}\n\n${env.DEVSCOPE_COMPACT}${comparison ? '\n\n' + comparison : ''}`;
  try {
    const comments = await github.paginate(github.rest.issues.listComments, {
      ...context.repo, issue_number: context.issue.number,
    });
    const previous = comments.find(comment =>
      comment.user?.type === 'Bot' && comment.body?.includes(marker)
    );
    if (previous) {
      await github.rest.issues.updateComment({ ...context.repo, comment_id: previous.id, body });
    } else {
      await github.rest.issues.createComment({ ...context.repo, issue_number: context.issue.number, body });
    }
  } catch (error) {
    if (error.status !== 403) throw error;
    core.warning('PR comment skipped: the token has no write permission.');
  }
};
