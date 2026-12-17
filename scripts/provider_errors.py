#!/usr/bin/env python3
# Copyright (c) 2026 LCetin
# SPDX-License-Identifier: MIT

"""Standard provider-side errors shared by all transports."""

from __future__ import annotations


class ProviderError(Exception):
    code = "provider-error"


class ProviderTimeoutError(ProviderError):
    code = "provider-timeout"


class ProviderConnectionError(ProviderError):
    code = "provider-connection-error"


class ProviderResponseError(ProviderError):
    code = "provider-response-error"


class ProviderToolCallError(ProviderError):
    code = "provider-tool-call-error"
