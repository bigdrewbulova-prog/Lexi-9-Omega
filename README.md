# Lexi PLE hardened candidate

The candidate commit is `aecdb7be0f1a6a6702443d720a66c4e2a8c525d6`. This Git bundle contains its two-commit history. The candidate's license and source are in its checkout.

To verify the bundle from a fresh directory:

```sh
curl -fL -o hardened.bundle https://raw.githubusercontent.com/bigdrewbulova-prog/Lexi-9-Omega/ple-judge-access-aecdb7be/hardened.bundle
echo '3f5310f38d7fe241903cdabdf964206a7db5751aa768f1b52a754a2a7b475478  hardened.bundle' | sha256sum -c -
git clone -b main ./hardened.bundle candidate
git -C candidate rev-parse HEAD
git -C candidate fsck --full --strict
```
