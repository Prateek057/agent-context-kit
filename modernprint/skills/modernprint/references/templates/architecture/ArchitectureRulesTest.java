// generated-by: modernprint <version> | commit: <sha> | date: <YYYY-MM-DD> | status: draft, review before relying on it
// Draft only. Phase 1 writes it under <out>/architecture/; nothing compiles it there.
// Slice 0 copies it to src/test/java/<base package path>/, copies architecture/archunit.properties to
// src/test/resources/ (needed: freeze(...) fails without it) and adds the dependency:
//   com.tngtech.archunit:archunit-junit5 (or archunit-junit4 for JUnit 4), test scope.
// Rules are at boundary level (modules and layers), matching 04 "Boundaries to keep". No class-level rules.
package <base.package>;

import com.tngtech.archunit.core.importer.ImportOption;
import com.tngtech.archunit.junit.AnalyzeClasses;
import com.tngtech.archunit.junit.ArchIgnore;
import com.tngtech.archunit.junit.ArchTest;
import com.tngtech.archunit.lang.ArchRule;

import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.noClasses;
import static com.tngtech.archunit.library.Architectures.layeredArchitecture;
import static com.tngtech.archunit.library.dependencies.SlicesRuleDefinition.slices;
import static com.tngtech.archunit.library.freeze.FreezingArchRule.freeze;

@AnalyzeClasses(packages = "<base.package>", importOptions = ImportOption.DoNotIncludeTests.class)
class ArchitectureRulesTest {

    // AR-02: no cycles between top-level modules.
    // Frozen: today's violations are recorded in archunit_store/ on the first run; only new ones fail.
    @ArchTest
    static final ArchRule ar02_no_module_cycles_frozen =
            freeze(slices().matching("<base.package>.(*)..").should().beFreeOfCycles());

    // AR-01: layer access as it is today (observed). Adjust the packages to 03-architecture-current.md.
    @ArchTest
    static final ArchRule ar01_layers_current =
            freeze(layeredArchitecture().consideringOnlyDependenciesInLayers()
                    .layer("Web").definedBy("<..web..>")
                    .layer("Service").definedBy("<..service..>")
                    .layer("Data").definedBy("<..repository..>")
                    .whereLayer("Web").mayNotBeAccessedByAnyLayer()
                    .whereLayer("Data").mayOnlyBeAccessedByLayers("Service"));

    // AR-03, target boundary from 04: modules use each other only through their api package.
    // Enable it in the slice that makes it true (see 08-migration-plan.md).
    @ArchIgnore(reason = "target rule, enabled in slice <id> per ADR-<nnn>")
    @ArchTest
    static final ArchRule ar03_target_module_api_only =
            noClasses().that().resideOutsideOfPackage("<..moduleA..>")
                    .should().dependOnClassesThat().resideInAPackage("<..moduleA.internal..>");
}
