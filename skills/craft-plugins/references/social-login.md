# Social Login

Sign-in and registration through OAuth providers (Google, Microsoft, Apple, GitHub and others, plus custom providers), by Verbb. OAuth and token handling come from Verbb's Auth module (`verbb/auth`), which wraps `league/oauth2-client` providers.

`verbb/social-login` (requires `verbb/auth`). Craft 5.

## Documentation

- GitHub: https://github.com/verbb/social-login (docs in `docs/`, changelog in `CHANGELOG.md`)
- Custom providers: `docs/developers/custom-providers.md`
- Settings: `docs/get-started/configuration.md`

## Common Pitfalls

- **A custom `ResourceOwner` that returns `false` for a claim the provider does not send.** Auth builds the `UserProfile` from every public zero-argument `get*()` method on the resource owner, and `UserProfile::getEmailVerified()` passes `true`, `false` or `null` through. Social Login reads that value in two places: Force Activation (`forceActivate && getEmailVerified() === true` from 2.0.21 to 2.0.28, `!== false` from 2.0.29) and first-time email matching (`=== true`). `false` means "the provider says unverified": the new user stays inactive and is never matched by email. Return `null` when the claim is absent, `false` only when the provider explicitly says unverified.
- **Trusting the changelog for auth changes.** 2.0.21 shipped the Force Activation gate under two one-line security entries and no behavior note. When a site extends Social Login or Auth classes, read the code diff of every update (`craftcms` skill, `references/dependency-updates.md`).
- **Placeholder emails on a domain the client does not own.** SSO-only users whose provider sends no email still need a unique email in Craft. Use a subdomain or domain the client controls (`<id>@sso.client-domain.example`), never `example.com` or a third party's domain: Craft and plugins send mail to that address, and whoever owns the domain receives it.
- **SSO-only users that can still use a password.** Craft keeps password login, password reset and activation mail available for every user unless you block them. Block all of it for SSO-only users (below).

## Configuration

`config/social-login.php` overrides the plugin settings (most are also in **Settings → Social Login**):

```php
<?php

return [
    'enableRegistration' => true,
    'userGroups' => [],          // groups new users are added to
    'forceActivate' => true,     // activate new users without Craft's activation flow
    'sendActivationEmail' => true,
    'populateProfile' => true,
    'syncProfile' => false,
];
```

Since 2.0.29, `forceActivate` also activates users whose provider does not report whether the email is verified (`getEmailVerified()` is `null`). Turn it off when new accounts get control panel access and should go through Craft's activation instead.

## Twig API

```twig
{{ craft.socialLogin.getNotice() }}
{{ craft.socialLogin.getError() }}

{% for provider in craft.socialLogin.getLoginProviders() %}
    <a href="{{ craft.socialLogin.getLoginUrl(provider.handle) }}">Sign in with {{ provider.name }}</a>
{% endfor %}
```

Also `getConnectUrl(handle)`, `getDisconnectUrl(handle)` and `isConnected(handle)` for account connections, and `getLoginUrl(handle, { rememberMe: 1 })` for a persistent session.

## Custom providers and resource owners

Register a provider class on `verbb\sociallogin\services\Providers::EVENT_REGISTER_PROVIDER_TYPES` (see `docs/developers/custom-providers.md`). When its OAuth provider builds its own resource owner (`createResourceOwner()`), every getter for an optional claim returns `null` when the claim is missing:

```php
public function getEmailVerified(): ?bool
{
    if (!array_key_exists('email_verified', $this->response)) {
        return null; // not sent: unknown, never false
    }

    return filter_var($this->response['email_verified'], FILTER_VALIDATE_BOOLEAN);
}
```

## SSO-only users

For accounts that must only sign in through the identity provider, block every password path in a module. How you mark a user as SSO-only (a user group, a field, the placeholder email domain) is the project's choice; `isSsoOnly()` below stands for it.

```php
use craft\elements\User;
use craft\events\AuthenticateUserEvent;
use craft\events\ModelEvent;
use craft\mail\Message;
use yii\base\Event;
use yii\mail\BaseMailer;
use yii\mail\MailEvent;

// No password login.
Event::on(User::class, User::EVENT_BEFORE_AUTHENTICATE, function(AuthenticateUserEvent $event) {
    /** @var User $user */
    $user = $event->sender;
    if ($this->isSsoOnly($user)) {
        $user->authError = User::AUTH_INVALID_CREDENTIALS;
    }
});

// No stored password.
Event::on(User::class, User::EVENT_BEFORE_SAVE, function(ModelEvent $event) {
    /** @var User $user */
    $user = $event->sender;
    if ($user->newPassword !== null && $this->isSsoOnly($user)) {
        $user->addError('newPassword', 'This account signs in through single sign-on.');
        $event->isValid = false;
    }
});

// No reset, activation or email-verification mail.
Event::on(BaseMailer::class, BaseMailer::EVENT_BEFORE_SEND, function(MailEvent $event) {
    $message = $event->message;
    if (!$message instanceof Message) {
        return;
    }
    $user = $message->variables['user'] ?? null;
    if (
        in_array($message->key, ['forgot_password', 'account_activation', 'verify_new_email'], true)
        && $user instanceof User
        && $this->isSsoOnly($user)
    ) {
        $event->isValid = false;
    }
});
```

`authError` set in `EVENT_BEFORE_AUTHENTICATE` makes `User::authenticate()` return `false` before the password is checked. `Message::setTo()` stores the recipient `User` in `$message->variables['user']`, which is how the mail listener finds it.
