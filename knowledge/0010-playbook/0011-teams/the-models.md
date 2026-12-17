# The Models

Up: [[teams-MOC|Teams]]

Which model and effort each kind of work launches on.

## The chart

The chart sits on 1100's System, where I change it. Each row is a work, its model and effort, and its backup's.

`python3 .claude/tools/launch.py chart` prints it, each work with what it covers.

## How it is used

Name each plan, mission and team launch's work from its row: `launch.py session --work "<its work>"`.

Work on two rows takes the higher one.

Work on no row takes the row nearest its risk: what a mistake there costs the sessions after it.

A launch's account is the one System's account rule sets for its model and effort.

A model banned on that account runs its row's backup, on the backup's own account. Both banned, the launch is refused.

A backup is never above its row: the model counts first, then the effort.

My own words on a launch win over the chart, but never over a ban.

A resumed session keeps its own model.
