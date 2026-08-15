#include "config_client.hpp"
#include "runtime_config.hpp"

#include <chrono>
#include <csignal>
#include <iostream>
#include <optional>
#include <thread>


namespace
{
volatile std::sig_atomic_t keep_running = 1;

void handle_stop(int)
{
    keep_running = 0;
}


void print_config(const RuntimeConfig& config)
{
    std::cout << std::boolalpha;
    std::cout << "Delivery price: "
              << config.delivery_price << '\n';
    std::cout << "Free delivery: "
              << config.free_delivery_enabled << '\n';
    std::cout << "Max active orders: "
              << config.max_active_orders << '\n';
}
}


int main()
{
    std::signal(SIGINT, handle_stop);

    ConfigClient config_client{
        "127.0.0.1",
        8000,
        "/runtime/configs/delivery-service"
    };

    std::optional<RuntimeConfig> last_config;
    bool previous_fetch_failed = false;

    std::cout << "C++ config consumer started\n";

    while (keep_running != 0)
    {
        const auto result = config_client.fetch();

        if (result.config.has_value())
        {
            if (previous_fetch_failed)
            {
                std::cout << "Config service recovered\n";
            }
            previous_fetch_failed = false;

            const bool version_changed =
                !last_config.has_value()
                || result.config->version_number
                    != last_config->version_number;

            if (version_changed)
            {
                std::cout << "\nNew config detected: ";

                if (last_config.has_value())
                {
                    std::cout << last_config->version_number;
                }
                else
                {
                    std::cout << "none";
                }

                std::cout << " -> "
                          << result.config->version_number
                          << '\n';

                print_config(*result.config);
                last_config = result.config;
            }
        }
        else
        {
            if (!previous_fetch_failed)
            {
                std::cerr << "Config update failed: "
                          << result.error << '\n';

                if (last_config.has_value())
                {
                    std::cerr << "Keeping last known version: "
                              << last_config->version_number
                              << '\n';
                }
            }

            previous_fetch_failed = true;
        }

        std::this_thread::sleep_for(
            std::chrono::seconds(3)
        );
    }

    std::cout << "\nC++ config consumer stopped\n";
    return 0;
}
