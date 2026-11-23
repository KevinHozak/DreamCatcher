fn main() {
    match dreamcatcher_lib::run_shared_fixture_qualification() {
        Ok(receipt) => println!("{}", receipt),
        Err(code) => {
            eprintln!("PORTAL_FIXTURE_ERROR:{code}");
            std::process::exit(2);
        }
    }
}
