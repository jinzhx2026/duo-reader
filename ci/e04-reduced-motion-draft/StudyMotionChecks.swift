@main
struct StudyMotionChecks {
    static func main() {
        precondition(!StudyMotionPolicy.suppress(systemReduced: false, quiet: false))
        precondition(StudyMotionPolicy.suppress(systemReduced: true, quiet: false))
        precondition(StudyMotionPolicy.suppress(systemReduced: false, quiet: true))
        precondition(StudyMotionPolicy.suppress(systemReduced: true, quiet: true))
        print("E04_STUDY_MOTION_POLICY_OK")
    }
}
