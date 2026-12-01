package installer

import (
	"os"
	"path"
	"testing"

	"github.com/stretchr/testify/assert"
	"github.com/syncloud/golib/config"
)

func TestReadOptional_Missing(t *testing.T) {
	content, err := readOptional(path.Join(t.TempDir(), "missing"))
	assert.NoError(t, err)
	assert.Equal(t, "", content)
}

func TestReadOptional_Existing(t *testing.T) {
	file := path.Join(t.TempDir(), "secret")
	assert.NoError(t, os.WriteFile(file, []byte("value"), 0600))

	content, err := readOptional(file)
	assert.NoError(t, err)
	assert.Equal(t, "value", content)
}

func TestGetOrCreateUuid_Stable(t *testing.T) {
	file := path.Join(t.TempDir(), "uuid")

	first, err := getOrCreateUuid(file)
	assert.NoError(t, err)
	assert.Len(t, first, 36)

	second, err := getOrCreateUuid(file)
	assert.NoError(t, err)
	assert.Equal(t, first, second)
}

func TestConfigTemplates_Oidc(t *testing.T) {
	out := t.TempDir()
	err := config.Generate("../../config", out, Variables{
		AppUrl:           "https://mastodon.example.com",
		AppDomain:        "mastodon.example.com",
		AuthUrl:          "https://auth.example.com",
		OIDCClientId:     App,
		OIDCClientSecret: "client-secret",
		OIDCRedirectUri:  "https://mastodon.example.com" + OIDCCallbackPath,
	})
	assert.NoError(t, err)

	env, err := os.ReadFile(path.Join(out, ".env.production"))
	assert.NoError(t, err)
	assert.Contains(t, string(env), "OIDC_ENABLED=true\n")
	assert.Contains(t, string(env), "OIDC_ISSUER=https://auth.example.com\n")
	assert.Contains(t, string(env), "OIDC_CLIENT_ID=mastodon\n")
	assert.Contains(t, string(env), "OIDC_CLIENT_SECRET=client-secret\n")
	assert.Contains(t, string(env), "OIDC_REDIRECT_URI=https://mastodon.example.com/auth/auth/openid_connect/callback\n")
	assert.Contains(t, string(env), "OIDC_USE_PKCE=true\n")
	assert.Contains(t, string(env), "OIDC_UID_FIELD=preferred_username\n")
	assert.Contains(t, string(env), "OMNIAUTH_ONLY=true\n")
	assert.NotContains(t, string(env), "{{")
}
