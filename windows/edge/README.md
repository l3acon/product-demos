# Microsoft Edge pilot

Use one AAP job template for one Windows Server 2022 lab machine. The server needs an existing machine-wide Microsoft Edge Stable installation. The AAP execution environment needs access to Microsoft’s download service. The playbook transfers the installer over WinRM, so the Windows server does not download the MSI from Microsoft.

## Walkthrough

1. Launch **Edge | Check or Update** with **Check**. Read the installed and approved versions in the job output. A check makes no installation changes.
2. Choose **Update**. Follow the tasks for transfer, signature verification, installation and cleanup. The final message reports the before and after versions.
3. Choose **Update** again. An equal or newer version skips the transfer and installation. A server without machine-wide Edge also skips the installation. An unreachable server needs another run after connectivity returns.

## Pilot configuration

- Use a Windows Full x64 lab member with the inventory tags `deployment=edge_demo` and `blueprint=windows_full`. The AWS inventory groups it under `deployment_edge_demo`. Limit the job to the dedicated member.
- Use `windows/edge/update.yml`, a Windows machine credential, and an execution environment with `ansible.windows` and WinRM support. The only survey variable is `edge_action`, a required choice of Check or Update. Default to Check.
- The optional `prepare_lab.yml` restores Defender real-time monitoring on the stock Windows Server 2022 lab image. Run it separately from the walkthrough.
- This lab pins one Stable x64 MSI. Select an approved release from [Microsoft’s catalog](https://edgeupdates.microsoft.com/api/products?view=enterprise) and review the version, URL and SHA-256 together before changing them. Never accept a download URL from the survey.
- Allow time for the WinRM transfer. The Update path checks the local hash and Microsoft signature before installing. It reports a restart request for review and never schedules a reboot. The cleanup tasks remove the job’s temporary folders on normal completion and handled failure. A lost connection or cancelled job may require manual cleanup.
- For a future production rollout, plan a persistent internal distribution point per network, release approval, reporting and a controlled rollout. Keep scheduling disabled during the pilot.
