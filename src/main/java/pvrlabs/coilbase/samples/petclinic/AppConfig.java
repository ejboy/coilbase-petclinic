package pvrlabs.coilbase.samples.petclinic;

import com.zaxxer.hikari.HikariDataSource;
import java.util.Objects;
import pvrlabs.coilbase.ConfigProperties;

/** Application-owned startup settings; the datasource remains owned by CoilBase. */
record AppConfig(String databaseUrl, String databaseUsername, String databasePassword,
                 boolean secureCookie, int port) {
    AppConfig {
        if (databaseUrl == null || databaseUrl.isBlank()) {
            throw new IllegalArgumentException("PETCLINIC_DB must not be blank");
        }
        Objects.requireNonNull(databaseUsername, "databaseUsername");
        Objects.requireNonNull(databasePassword, "databasePassword");
        if (port < 0 || port > 65535) {
            throw new IllegalArgumentException("PORT must be between 0 and 65535");
        }
    }

    static AppConfig from(ConfigProperties properties) {
        return new AppConfig(
                properties.string("petclinic.db.url", "PETCLINIC_DB", "jdbc:h2:mem:petclinic;DB_CLOSE_DELAY=-1"),
                properties.string("petclinic.db.user", "PETCLINIC_DB_USER", ""),
                properties.string("petclinic.db.password", "PETCLINIC_DB_PASSWORD", ""),
                properties.bool("petclinic.secure-cookie", "PETCLINIC_SECURE_COOKIE", true),
                properties.integer("petclinic.port", "PORT", 8080, 0, 65535));
    }

    HikariDataSource createDataSource() {
        var source = new HikariDataSource();
        source.setJdbcUrl(databaseUrl);
        source.setUsername(databaseUsername);
        source.setPassword(databasePassword);
        return source;
    }
}
