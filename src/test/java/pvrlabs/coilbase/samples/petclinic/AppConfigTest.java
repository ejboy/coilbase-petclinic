package pvrlabs.coilbase.samples.petclinic;

import static org.junit.jupiter.api.Assertions.*;

import java.util.Map;
import org.junit.jupiter.api.Test;
import pvrlabs.coilbase.ConfigProperties;

class AppConfigTest {
    @Test void readsExplicitSettingsIncludingEmptyCredentials() {
        var config = AppConfig.from(new ConfigProperties(Map.of(
                "petclinic.db.url", "jdbc:h2:mem:test",
                "petclinic.db.user", "",
                "petclinic.db.password", "",
                "petclinic.secure-cookie", "false",
                "petclinic.port", "0")));
        assertEquals(new AppConfig("jdbc:h2:mem:test", "", "", false, 0), config);
    }

    @Test void rejectsMalformedSettingsBeforeStartup() {
        for (String port : new String[]{"", "http", "-1", "65536"}) {
            assertInvalid("petclinic.port", port);
        }
        for (String cookie : new String[]{"", "False", "TRUE", "yes"}) {
            assertInvalid("petclinic.secure-cookie", cookie);
        }
    }

    private static void assertInvalid(String key, String value) {
        var properties = new ConfigProperties(Map.of(key, value));
        var error = assertThrows(IllegalArgumentException.class, () -> AppConfig.from(properties));
        assertTrue(error.getMessage().contains(key));
    }

    @Test void validatesEssentialSettings() {
        assertThrows(IllegalArgumentException.class, () -> new AppConfig(" ", "", "", true, 8080));
        assertThrows(IllegalArgumentException.class, () -> new AppConfig("jdbc:h2:mem:test", "", "", true, -1));
        assertThrows(IllegalArgumentException.class, () -> new AppConfig("jdbc:h2:mem:test", "", "", true, 65536));
        assertDoesNotThrow(() -> new AppConfig("jdbc:h2:mem:test", "", "", true, 0));
    }

    @Test void configuresDatasourceWithoutStartingOrSizingPool() {
        var config = new AppConfig("jdbc:h2:mem:test", "user", "password", false, 1234);
        try (var source = config.createDataSource()) {
            assertEquals(config.databaseUrl(), source.getJdbcUrl());
            assertEquals(config.databaseUsername(), source.getUsername());
            assertEquals(config.databasePassword(), source.getPassword());
            assertFalse(source.isRunning());
        }
    }
}
