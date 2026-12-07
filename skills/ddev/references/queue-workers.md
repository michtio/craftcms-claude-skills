# ddev: running Craft's queue worker

## A daemon, not a hook

Run a long-lived `craft queue/listen` as a `web_extra_daemons` entry in `.ddev/config.yaml`. DDEV turns it into a supervisord program inside the web container, which starts it with the project and restarts it when it dies.

```yaml
# .ddev/config.yaml
web_extra_daemons:
  - name: "queue"
    command: "php /var/www/html/craft queue/listen --verbose"
    directory: /var/www/html
```

Point `command` at the `craft` script by its absolute in-container path. When Craft lives in a subfolder of the repository, include it: `php /var/www/html/<craft-root>/craft queue/listen --verbose`. `directory` is the absolute in-container path the daemon starts in. The command must stay in the foreground (supervisord manages it), which `queue/listen` does.

Never start the worker from a hook:

```yaml
# WRONG: ddev start never finishes
hooks:
  post-start:
    - exec: php craft queue/listen
```

`post-start` `exec` hooks run to completion before `ddev start` returns, and `queue/listen` never exits, so `ddev start` hangs.

## Operating it

- The generated supervisord program (`[program:queue]`, group `webextradaemons`) has `autorestart=true` and `startretries=15`: a worker that crashes comes back, and one that fails 15 starts in a row stays down until restarted.
- Its output goes to the container log: `ddev logs` (add `-f` to follow).
- Restart it after changing job classes or config, because the worker keeps the old code loaded: `ddev exec supervisorctl restart webextradaemons:queue` (all daemons: `ddev exec supervisorctl restart 'webextradaemons:*'`).
- Changes to `web_extra_daemons` itself need `ddev restart`.

With a listener running, set Craft's `runQueueAutomatically` to `false` for the environment so web requests stop running jobs as well (`craftcms` skill, `references/queue-jobs.md`).

Source: DDEV docs, "Running Extra Daemons Using `web_extra_daemons`" (https://docs.ddev.com/en/stable/users/extend/customization-extendibility/), and the supervisord template in `pkg/ddevapp/config.go`.
