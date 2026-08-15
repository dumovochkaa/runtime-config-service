#pragma once

#include "runtime_config.hpp"

#include <httplib.h>

#include <optional>
#include <string>


struct ConfigFetchResult
{
    std::optional<RuntimeConfig> config;
    std::string error;
};


class ConfigClient
{
public:
    ConfigClient(
        std::string host,
        int port,
        std::string path
    );

    ConfigFetchResult fetch();

private:
    httplib::Client http_client_;
    std::string path_;
};
