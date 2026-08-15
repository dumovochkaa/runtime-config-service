#include "config_client.hpp"

#include <nlohmann/json.hpp>

#include <string>
#include <utility>


ConfigClient::ConfigClient(
    std::string host,
    int port,
    std::string path
)
    : http_client_(host, port),
      path_(std::move(path))
{
    http_client_.set_connection_timeout(2, 0);
    http_client_.set_read_timeout(2, 0);
}


ConfigFetchResult ConfigClient::fetch()
{
    const auto response = http_client_.Get(path_);

    if (!response)
    {
        return {
            std::nullopt,
            "request failed"
        };
    }

    if (response->status != 200)
    {
        return {
            std::nullopt,
            "HTTP " + std::to_string(response->status)
        };
    }

    try
    {
        const auto document =
            nlohmann::json::parse(response->body);

        const auto& payload = document.at("payload");

        return {
            RuntimeConfig{
                document.at("version_number").get<int>(),
                payload.at("delivery_price").get<int>(),
                payload.at("free_delivery_enabled").get<bool>(),
                payload.at("max_active_orders").get<int>()
            },
            {}
        };
    }
    catch (const nlohmann::json::exception& error)
    {
        return {
            std::nullopt,
            std::string{"invalid JSON: "} + error.what()
        };
    }
}
