# Releasing a new version

The package is published to PyPI by the GitHub workflow
`.github/workflows/publish.yml`. It uses PyPI *trusted publishing*: PyPI
trusts this repository's workflow directly, so no password or API token
is stored anywhere.

## One-time setup

Do these once, before the first release.

1. **The name.** The package is `agent-provenance` on PyPI (`pip install
   agent-provenance`, `import agent_provenance`). The GitHub repository
   keeps the name `takapay-guard`; the trusted publisher below must name
   the repository as it is on GitHub. If the repository is ever renamed,
   update the trusted publisher on PyPI to match.
2. **PyPI account.** Create an account at <https://pypi.org/account/register/>
   and turn on two-factor authentication (PyPI requires it).
3. **Pending trusted publisher on PyPI.** At
   <https://pypi.org/manage/account/publishing/>, under "Add a new pending
   publisher", choose GitHub and enter:
   - PyPI Project Name: `agent-provenance`
   - Owner: `s4m404`
   - Repository name: `takapay-guard`
   - Workflow name: `publish.yml`
   - Environment name: `pypi`

   "Pending" means the project doesn't exist yet; the first upload
   creates it under your account.
4. **Optional: the same on TestPyPI**, a separate practice site with its
   own account: register at <https://test.pypi.org/account/register/>, then
   add the pending publisher at
   <https://test.pypi.org/manage/account/publishing/> with the same values
   except Environment name: `testpypi`.
5. **GitHub environments.** In the repository on GitHub: Settings →
   Environments → New environment, name it `pypi`. Under "Deployment
   protection rules", tick "Required reviewers" and add yourself, so
   nothing is uploaded until you click "Approve". Do the same for
   `testpypi` if you did step 4.

## Each release

1. **Version and changelog.** In a pull request, set `__version__` in
   `src/agent_provenance/__init__.py` (the only place the version is written)
   and add a section for it at the top of `CHANGELOG.md`. A test checks
   that the two agree. Merge the pull request.
2. **Optional: practice on TestPyPI.** On GitHub: Actions → publish →
   Run workflow (branch `main`). It builds the package, runs every test
   against the built wheel, then uploads to TestPyPI. Try it in a fresh
   virtual environment:

   ```bash
   pip install -i https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ agent-provenance
   ```

   TestPyPI refuses a second upload of the same version; the workflow
   skips it instead of failing.
3. **Release.** On GitHub: Releases → Draft a new release. Click "Choose a
   tag", type `v` plus the version (for example `v0.1.0`) and choose
   "Create new tag on publish", target `main`. Title: the same tag. Paste
   that version's changelog section into the description. Click "Publish
   release".
4. **Approve.** The publish workflow starts (Actions tab). It stops if the
   tag doesn't match the package version, or if any test fails. If you set
   required reviewers, click "Review deployments" → "Approve and deploy".
5. **Check.** The package appears at <https://pypi.org/project/agent-provenance/>.
   In a fresh virtual environment:

   ```bash
   pip install agent-provenance
   ```

A version number can be uploaded to PyPI only once, even after it's
deleted. To fix a broken release, publish a new version (for example
0.1.1).
